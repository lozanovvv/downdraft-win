"""Голос ответа. Речь создаётся на вашем компьютере, текст никуда не отправляется."""
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
# by lozanovvv_

import numpy as np

from . import setup
from .config import log

REPO, REVISION = "rhasspy/piper-voices", "v1.0.0"
NAMES = {"dmitri": "Дмитрий", "denis": "Денис", "ruslan": "Руслан", "irina": "Ирина",
         "system": "Голос Mac" if sys.platform == "darwin" else "Голос Windows"}
OWN = sys.platform in ("win32", "darwin")       # у системы есть свои голоса
# by lozanovvv_
LONGEST = 400


def clean(text):
    """Оставляет то, что имеет смысл произносить."""
    text = re.sub(r"https?://\S+|www\.\S+", " ссылка ", text)
    text = re.sub(r"[*_`#|<>\[\]{}«»\"]|[\U0001F000-\U0001FFFF\u2600-\u27BF]", " ", text)
    text = re.sub(r"\s+([.,!?:;])", r"\1", " ".join(text.split()))
    if len(text) > LONGEST:
        cut = text[:LONGEST]
        # by lozanovvv_
        text = cut[:max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? ")) + 1] or \
            cut.rsplit(" ", 1)[0]
    return text if re.search(r"\w", text) else ""


def is_english(text):
    return not re.search(r"[а-яё]", text, re.I)


class Mouth(threading.Thread):
    # by lozanovvv_
    def __init__(self, cfg, on_level, status, taken=lambda: False):
        super().__init__(daemon=True, name="mouth")
        self.cfg, self.on_level, self.status = cfg, on_level, status
        self.taken = taken          # человек сейчас говорит сам
        self.queue = queue.Queue()
        self.turn = 0               # растёт, когда речь пора оборвать
        self.sounding = False
        self.quiet_from = 0.0
        self.voice = self.loaded = None
        self.windows = None
    # by lozanovvv_

    # --- управление ---
    def say(self, text):
        text = clean(text)
        if text and self.cfg["voice"] != "off":
            self.turn += 1          # новый ответ сменяет прежний
            self.queue.put((self.turn, text))

    def hush(self):
        self.turn += 1
    # by lozanovvv_

    def choose(self):
        """Голос выбран в настройках: сразу слышно, какой он."""
        self.hush()
        name = self.cfg["voice"]
        if name != "off":
            self.say(f"На связи {NAMES[name].lower()}." if name == "system"
                     else f"На связи {NAMES[name]}. Жду команду.")

    def deaf(self):
        # by lozanovvv_
        """Пока звучит ответ, микрофон его не слушает: иначе он станет командой."""
        return self.sounding or time.monotonic() < self.quiet_from

    # --- голоса ---
    def _load(self, name):
        if self.loaded == name:
            return
        setup.install_voice(lambda: self.status("Скачиваю голос, около 100 МБ. Один раз."))
        from huggingface_hub import hf_hub_download
        from piper_tts import PiperVoice
        # by lozanovvv_
        file = f"ru/ru_RU/{name}/medium/ru_RU-{name}-medium.onnx"
        paths = []
        for f in (file, file + ".json"):
            try:
                paths.append(hf_hub_download(REPO, f, revision=REVISION, local_files_only=True))
            except Exception:       # ещё не скачан
                if not paths:
                    self.status(f"Скачиваю голос {NAMES[name]}, около 60 МБ. Один раз.")
                paths.append(hf_hub_download(REPO, f, revision=REVISION))
        self.voice, self.loaded = PiperVoice.load(paths[0], config_path=paths[1]), name
        # by lozanovvv_
        log.info("voice %s", name)

    def _system(self, text):
        """Встроенный голос системы под язык текста."""
        if sys.platform == "darwin":
            yield self._mac(text)
            return
        if sys.platform != "win32":
            raise RuntimeError("в этой системе нет своего голоса")
        import comtypes.client as com
        # by lozanovvv_
        if self.windows is None:
            self.windows = com.CreateObject("SAPI.SpVoice")
        lang = "409" if is_english(text) else "419"
        found = self.windows.GetVoices(f"Language={lang}", "")
        if not found.Count:
            raise RuntimeError("в Windows нет голоса для этого языка")
        self.windows.Voice = found.Item(0)
        memory = com.CreateObject("SAPI.SpMemoryStream")
        memory.Format.Type = 22                         # 22 кГц, 16 бит, моно
        self.windows.AudioOutputStream = memory
        # by lozanovvv_
        self.windows.Speak(text, 0)
        raw = np.frombuffer(bytes(bytearray(memory.GetData())), np.int16)
        yield 22050, raw.astype(np.float32) / 32768

    @staticmethod
    def _mac(text):
        """say выбирает голос сам, нам нужен русский или английский."""
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "say.wav"
            base = ["say", "-o", str(file), "--file-format=WAVE", "--data-format=LEI16@22050"]
            # by lozanovvv_
            voice = "Samantha" if is_english(text) else "Milena"
            if subprocess.run([*base, "-v", voice, "--", text], capture_output=True).returncode:
                raise RuntimeError(f"голос {voice} не установлен в настройках Mac")
            with wave.open(str(file)) as w:
                raw = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        return 22050, raw.astype(np.float32) / 32768

    def _sound(self, text):
        """Куски звука по мере готовности: первая фраза звучит, пока готовится вторая."""
        name = self.cfg["voice"]
        # by lozanovvv_
        if name == "system" or is_english(text) and OWN:
            try:
                yield from self._system(text)
                return
            except Exception as e:
                if name == "system":
                    raise
                log.info("english voice: %r", e)
        self._load(name)
        for chunk in self.voice.synthesize(text):
            # by lozanovvv_
            yield chunk.sample_rate, chunk.audio_float_array

    # --- звучание ---
    def run(self):
        if sys.platform == "win32":
            sys.coinit_flags = 0    # тот же режим COM, что и в eyes
            import comtypes
            try:
                comtypes.CoInitializeEx(0)
            except OSError:         # этот поток уже подготовлен
                # by lozanovvv_
                pass
        if self.cfg["voice"] not in ("off", "system"):
            try:                    # готовим заранее, чтобы первый ответ не ждал
                self._load(self.cfg["voice"])
            except Exception as e:
                log.warning("voice: %r", e)
        while True:
            turn, text = self.queue.get()
            if turn != self.turn:
                continue
            # by lozanovvv_
            try:
                self._play(turn, self._sound(text))
            except Exception as e:
                log.warning("voice failed: %r", e)
                self.status(f"Голос не сработал: {e}. Ответы видны на экране.")

    def _play(self, turn, sound):
        import sounddevice as sd
        stream = None
        try:
            # by lozanovvv_
            for rate, audio in sound:
                if stream is None:
                    if turn != self.turn or self.taken():
                        return      # человек уже говорит, не перебиваем
                    self.sounding = True
                    stream = sd.OutputStream(samplerate=rate, channels=1, dtype="float32")
                    stream.start()
                for i in range(0, len(audio), 1024):
                    if turn != self.turn:
                        stream.abort()
                        # by lozanovvv_
                        return
                    part = np.asarray(audio[i:i + 1024], np.float32) * 0.8
                    self.on_level(min(1.0, float(np.sqrt(np.mean(part * part))) * 4))
                    stream.write(part.reshape(-1, 1))
            if stream:
                stream.stop()       # дождаться последних звуков
        finally:
            if stream:
                stream.close()
                self.quiet_from = time.monotonic() + 0.25       # эхо комнаты
            # by lozanovvv_
            self.sounding = False
            self.on_level(0.0)
