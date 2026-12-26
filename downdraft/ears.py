"""Слух: микрофон, поиск конца фразы и распознавание речи на вашем компьютере."""
import os
import platform
import queue
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
# by lozanovvv_

import numpy as np

from .config import log

RATE = 16000
BLOCK = 480                 # 30 мс
SPECULATE = 7               # 210 мс тишины: начинаем распознавать заранее
FINISH = 15                 # 450 мс тишины: фраза закончена
CAREFUL = 20                # 600 мс в точных режимах: не рвём фразу на вдохе
# by lozanovvv_
PARTIAL_EVERY = 0.45
MAX_SECONDS = 28
GHOSTS = re.compile(        # whisper выдумывает эти фразы на тишине
    r"субтитр|продолжение следует|спасибо за (просмотр|внимание)|dimatorzok|"
    r"thanks? (you )?for watching|subtitles by|amara\.org|^you$|подпис\w+ на канал", re.I)
HINT = {"ru": "Открой Discord, Chrome, YouTube, Steam, Telegram. Нажми клавишу T, F5, Enter, пробел.",
        "en": "Open Discord, Chrome, YouTube, Steam, Telegram. Press the T key, F5, Enter, space."}


def _bare(text):
    # by lozanovvv_
    return " ".join(re.sub(r"[^\w]+", " ", text.lower()).split())


def is_ghost(text):
    """Выдумка на тишине: титры или наша же подсказка, повторённая слово в слово."""
    bare = _bare(text)
    return bool(GHOSTS.search(text)) or len(bare.split()) > 3 and \
        any(bare in _bare(h) for h in HINT.values())


# by lozanovvv_
def _add_cuda_dlls():
    """Библиотеки NVIDIA ставятся через pip, путь к ним надо показать Windows."""
    if sys.platform != "win32":
        return
    for base in map(Path, sys.path):
        for d in base.glob("nvidia/*/bin"):
            os.add_dll_directory(str(d))
            os.environ["PATH"] = f"{d}{os.pathsep}{os.environ['PATH']}"


# by lozanovvv_
class AppleModel:
    """Whisper на графическом ядре Apple с тем же вызовом, что у faster-whisper."""

    def __init__(self, name):
        import mlx_whisper
        self.run = mlx_whisper.transcribe
        self.repo = "mlx-community/whisper-" + name + ("" if "turbo" in name else "-mlx")
        self.transcribe(np.zeros(RATE, np.float32), "ru")

    def transcribe(self, audio, language=None, initial_prompt=None, hotwords=None,
                   # by lozanovvv_
                   temperature=0.0, **_):
        hint = " ".join(x for x in (initial_prompt, hotwords) if x) or None
        out = self.run(audio, path_or_hf_repo=self.repo, language=language, verbose=None,
                       initial_prompt=hint, condition_on_previous_text=False,
                       temperature=tuple(temperature) if isinstance(temperature, list)
                       else temperature)
        segments = [SimpleNamespace(text=s["text"], avg_logprob=s["avg_logprob"],
                                    no_speech_prob=s["no_speech_prob"]) for s in out["segments"]]
        lang = out.get("language") or language or "ru"
        return segments, SimpleNamespace(language=lang, all_language_probs=[(lang, 1.0)])
# by lozanovvv_


class Recognizer:
    def __init__(self, cfg, status):
        self.cfg = cfg
        self.status = status
        self.model = None
        self.gpu = False
        self.name = ""
        self.last = "ru"            # язык прошлой фразы
        # by lozanovvv_
        self.words = lambda: ""     # имена открытых программ

    def wanted(self):
        if self.cfg["whisper"] != "auto":
            return self.cfg["whisper"]
        return "large-v3" if self.cfg["hearing"] == "max" else "large-v3-turbo"

    def load(self):
        _add_cuda_dlls()
        if sys.platform == "darwin" and platform.machine() == "arm64":
            # by lozanovvv_
            try:
                want = self.wanted()
                self.status("Загружаю распознавание речи. Первый раз это займёт несколько минут.")
                self.model = AppleModel(want)
                self.gpu, self.name = True, want
                log.info("whisper %s on apple gpu", want)
                return
            except Exception as e:
                log.warning("mlx whisper failed: %r", e)
        from faster_whisper import WhisperModel
        # by lozanovvv_
        want = self.wanted()
        self.status("Загружаю распознавание речи. Первый раз это займёт несколько минут.")
        plans = [("cuda", "int8_float16", want), ("cuda", "int8_float16", "large-v3-turbo"),
                 ("cpu", "int8", "small" if want.startswith("large") else want)]
        self.model = None           # сначала освобождаем видеопамять
        error = None
        for device, compute, name in plans:
            try:
                model = WhisperModel(name, device=device, compute_type=compute)
                list(model.transcribe(np.zeros(RATE, np.float32), language="ru")[0])
                # by lozanovvv_
                self.model, self.gpu, self.name = model, device == "cuda", name
                log.info("whisper %s on %s", name, device)
                return
            except Exception as e:
                error = e
                log.warning("whisper %s on %s failed: %r", name, device, e)
        raise RuntimeError(f"распознавание речи не запустилось: {error}")

    def _start(self, audio, lang, beam, final, hint):
        return self.model.transcribe(
            # by lozanovvv_
            audio, language=lang, beam_size=beam, vad_filter=final,
            condition_on_previous_text=False, without_timestamps=True,
            temperature=[0.0, 0.2, 0.4] if final else 0.0, initial_prompt=HINT[hint],
            hotwords=self.words() or None if final else None)

    @staticmethod
    def _collect(segments):
        """(текст, уверенность)."""
        good = [s for s in segments if s.no_speech_prob < 0.75 and s.avg_logprob > -1.2]
        text = " ".join(s.text.strip() for s in good).strip()
        # by lozanovvv_
        sure = sum(s.avg_logprob for s in good) / len(good) if good else -9.0
        return ("", -9.0) if is_ghost(text) else (text, sure)

    def text(self, audio, final=True):
        careful = final and self.gpu and self.cfg["hearing"] != "fast"
        beam = 5 if careful else 3 if final and self.gpu else 1
        lang = self.cfg["language"]
        if lang != "auto":
            return self._collect(self._start(audio, lang, beam, final, lang)[0])[0]
        # язык и текст за один проход: отдельное определение языка удваивало ожидание
        # by lozanovvv_
        segments, info = self._start(audio, None, beam, final, self.last)
        probs = dict(info.all_language_probs or [])
        ru, en = probs.get("ru", 0), probs.get("en", 0)
        first, second = ("ru", "en") if ru >= en else ("en", "ru")
        if info.language != first or first != self.last:
            segments, _ = self._start(audio, first, beam, final, first)
        self.last = first
        text, sure = self._collect(segments)
        if careful and min(ru, en) > 0.25 * max(ru, en):    # язык неясен: сверяем оба
            other, better = self._collect(self._start(audio, second, beam, final, second)[0])
            # by lozanovvv_
            if other and better > sure + 0.05:
                text = other
        return text


class Phrase:
    """Делит поток звука на фразы. Порог подстраивается под шум комнаты."""

    def __init__(self):
        self.floor = 0.004
        # by lozanovvv_
        self.pre = []
        self.finish = FINISH
        self.hold = False           # кнопка нажата: конец фразы решает человек
        self.reset()

    def reset(self):
        self.blocks = []
        self.silent = 0
        self.voiced = 0
        self.active = False
    # by lozanovvv_

    def feed(self, block):
        """Возвращает: None, 'start', 'speech', 'pause' или 'end'."""
        level = float(np.sqrt(np.mean(block * block)))
        loud = level > max(self.floor * 3.0, 0.006)
        if not self.active:
            self.floor += (min(level, 0.05) - self.floor) * (0.05 if not loud else 0.004)
            self.pre = (self.pre + [block])[-12:]
            self.voiced = self.voiced + 1 if loud else 0
            if self.voiced < 3:
                # by lozanovvv_
                return None
            self.active, self.blocks, self.silent = True, list(self.pre), 0
            self.pre = []
            return "start"
        self.blocks.append(block)
        self.silent = 0 if loud else self.silent + 1
        if self.silent >= self.finish and not self.hold or \
                len(self.blocks) * BLOCK > MAX_SECONDS * RATE:
            return "end"
        return "pause" if self.silent == SPECULATE else "speech"
    # by lozanovvv_

    def audio(self):
        return np.concatenate(self.blocks)


class Ears(threading.Thread):
    def __init__(self, cfg, on_partial, on_final, on_level, status, on_ready):
        super().__init__(daemon=True, name="ears")
        self.cfg = cfg
        self.rec = Recognizer(cfg, status)
        # by lozanovvv_
        self.on_partial, self.on_final = on_partial, on_final
        self.on_level, self.status, self.on_ready = on_level, status, on_ready
        self.blocks = queue.Queue(maxsize=400)
        self.listening = threading.Event()
        self.jobs = queue.Queue()
        self.stream = None
        self.lock = threading.Lock()
        self.phrase = Phrase()
        self.failed = ""
        self.deaf = lambda: False   # звучит голос самого агента
    # by lozanovvv_

    # --- включение и выключение микрофона ---
    def open(self):
        with self.lock:
            if self.stream:
                return
            import sounddevice as sd
            while not self.blocks.empty():
                self.blocks.get_nowait()

            # by lozanovvv_
            def grab(data, frames, when, flags):
                try:
                    self.blocks.put_nowait(data[:, 0].copy())
                except queue.Full:
                    pass
            stream = sd.InputStream(samplerate=RATE, blocksize=BLOCK, channels=1,
                                    dtype="float32", device=self.cfg["microphone"],
                                    callback=grab)
            stream.start()
            self.stream = stream
            # by lozanovvv_
            self.listening.set()

    def close(self):
        with self.lock:
            self.listening.clear()
            if self.stream:
                self.stream.stop()
                self.stream.close()
                self.stream = None
            self.on_level(0.0)
    # by lozanovvv_

    def finish(self):
        """Кнопку отпустили: дослушать записанное и сразу распознать."""
        self.close()
        self.blocks.put(None)

    # --- распознавание ---
    def retune(self):
        """Другая точность. Прежняя модель слушает, пока новая скачивается."""
        def fetch():
            # by lozanovvv_
            name = self.rec.wanted()
            if self.failed or not self.rec.gpu or name == self.rec.name:
                if name == "large-v3" and not self.rec.gpu:
                    self.status("Максимальному распознаванию нужна видеокарта NVIDIA "
                                "или чип Apple.")
                return
            try:
                apple = isinstance(self.rec.model, AppleModel)
                if name == "large-v3":
                    self.status("Готовлю максимальное распознавание. Первый раз скачивается "
                                # by lozanovvv_
                                "около 3 ГБ, до этого работает прежнее.")
                if apple:
                    from huggingface_hub import snapshot_download
                    snapshot_download("mlx-community/whisper-" + name
                                      + ("" if "turbo" in name else "-mlx"))
                else:
                    from faster_whisper import download_model
                    download_model(name)
                self.jobs.put(("load", 0, None))
            except Exception as e:
                # by lozanovvv_
                log.warning("download %s: %r", name, e)
                self.status(f"Модель речи не скачалась: {e}. Работает прежняя.")
        threading.Thread(target=fetch, daemon=True, name="fetch").start()

    def _swap(self):
        want = self.rec.wanted()
        if want == self.rec.name:
            return
        self.rec.load()
        self.status("Новое распознавание работает." if self.rec.name == want else
                    # by lozanovvv_
                    "Максимальной модели не хватило видеопамяти, оставлена точная.")

    def run(self):
        try:
            self.rec.load()
        except Exception as e:
            self.failed = str(e)
            self.status(f"Голос недоступен: {e}. Команды можно печатать.")
            return
        self.on_ready()
        # by lozanovvv_
        threading.Thread(target=self._work, daemon=True, name="whisper").start()
        phrase, version, last_partial = self.phrase, 0, 0.0
        while True:
            try:
                block = self.blocks.get(timeout=0.3)
            except queue.Empty:
                if not self.listening.is_set() and phrase.active:
                    phrase.reset()      # микрофон выключили посреди фразы
                    self.on_final("")
                continue
            # by lozanovvv_
            if block is None:
                if phrase.active:
                    kind = "commit" if phrase.silent >= SPECULATE else "final"
                    self.jobs.put((kind, version, phrase.audio()))
                    phrase.reset()
                else:
                    self.on_final("")
                continue
            if self.deaf():
                if phrase.active:
                    # by lozanovvv_
                    phrase.reset()
                self.on_level(0.0)
                continue
            self.on_level(min(1.0, float(np.sqrt(np.mean(block * block))) * 9))
            phrase.finish = FINISH if self.cfg["hearing"] == "fast" else CAREFUL
            event = phrase.feed(block)
            now = time.monotonic()
            if event == "start":
                version += 1
                last_partial = now
            # by lozanovvv_
            elif event == "speech" and phrase.silent == 0 and self.rec.gpu \
                    and now - last_partial > PARTIAL_EVERY and self.jobs.empty():
                last_partial = now
                version += 1
                self.jobs.put(("partial", version, phrase.audio()))
            elif event == "speech" and phrase.silent == 0:
                pass
            elif event == "pause":
                version += 1
                self.jobs.put(("early", version, phrase.audio()))
            # by lozanovvv_
            elif event == "end":
                # если после ранней попытки человек не говорил, её результат годится
                kind = "commit" if phrase.silent >= phrase.finish else "final"
                self.jobs.put((kind, version, phrase.audio()))
                phrase.reset()

    def _work(self):
        early = (None, "")
        while True:
            kind, version, audio = self.jobs.get()
            # by lozanovvv_
            try:
                if kind == "load":
                    self._swap()
                    continue
                if kind == "commit" and early[0] == version:
                    text = early[1]
                else:
                    text = self.rec.text(audio, final=kind != "partial")
                if kind == "early":
                    early = (version, text)
                # by lozanovvv_
                if kind in ("partial", "early"):
                    if text:
                        self.on_partial(text, "pause" if kind == "early" and not self.phrase.hold
                                        else "mid")
                else:
                    self.on_final(text)
            except Exception as e:
                log.exception("recognition failed")
                self.status(f"Ошибка распознавания: {e}")
