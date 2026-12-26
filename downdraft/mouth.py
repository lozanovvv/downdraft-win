"""Голос ответа. Речь создаётся на вашем компьютере, текст никуда не отправляется."""
import json
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
# by lozanovvv_
from pathlib import Path

import numpy as np

from . import reading, words
from .config import log
from .words import tr

NAMES = {"aidar": "Айдар", "kseniya": "Ксения", "eugene": "Евгений", "baya": "Бая",
         "system": "Голос Mac" if sys.platform == "darwin" else "Голос Windows"}
# by lozanovvv_
# у каждого голоса есть английская пара: русский текст читает Айдар, английский Alex
ENGLISH = {"aidar": "M1", "kseniya": "F1", "eugene": "M2", "baya": "F4"}
IDLE = 600          # столько секунд молчания, и процесс голоса закрывается
LONGEST = 400


def clean(text):
    """Оставляет то, что имеет смысл произносить."""
    text = re.sub(r"https?://\S+|www\.\S+", " ссылка ", text)
    text = re.sub(r"[*_`#|<>\[\]{}«»\"]|[\U0001F000-\U0001FFFF\u2600-\u27BF]", " ", text)
    # by lozanovvv_
    text = re.sub(r"\s+([.,!?:;])", r"\1", " ".join(text.split()))
    if len(text) > LONGEST:
        cut = text[:LONGEST]
        text = cut[:max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? ")) + 1] or \
            cut.rsplit(" ", 1)[0]
    return text if re.search(r"\w", text) else ""


def is_english(text):
    return not re.search(r"[а-яё]", text, re.I)
# by lozanovvv_


class Speaker:
    """Связь с процессом голоса. Запускается при первой нужде, закрывается от безделья."""

    def __init__(self, notice):
        self.notice, self.child = notice, None

    def ask(self, who, english, text):
        """Звук одной фразы. Пустой текст только готовит голос."""
        # by lozanovvv_
        if self.child is None or self.child.poll() is not None:
            root = Path(__file__).resolve().parent.parent
            self.child = subprocess.Popen(
                [sys.executable, "-m", "downdraft.speaker"], cwd=root, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=0x08000000 if sys.platform == "win32" else 0)
        line = json.dumps({"who": who, "english": english, "text": text}) + "\n"
        try:
            self.child.stdin.write(line.encode())
            self.child.stdin.flush()
            # by lozanovvv_
            while True:
                head = json.loads(self.child.stdout.readline())
                if "notice" not in head:
                    break
                self.notice(head["notice"])
            if "error" in head:
                raise RuntimeError(head["error"])
            return head["rate"], np.frombuffer(self.child.stdout.read(head["size"]), np.float32)
        except (OSError, ValueError) as e:
            self.close()
            # by lozanovvv_
            raise RuntimeError(f"голос закрылся: {e}") from e

    def close(self):
        child, self.child = self.child, None
        if child:
            child.kill()
            child.wait(5)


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
        self.speaker = Speaker(status)
        self.windows = None
    # by lozanovvv_

    # --- управление ---
    def say(self, text):
        text = clean(tr(text))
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

    def warm(self):
        # by lozanovvv_
        """Задача началась: готовим голос, пока ИИ думает."""
        if self.cfg["voice"] not in ("off", "system") and self.speaker.child is None:
            self.queue.put((0, ""))

    def deaf(self):
        """Пока звучит ответ, микрофон его не слушает: иначе он станет командой."""
        return self.sounding or time.monotonic() < self.quiet_from

    # --- голоса ---
    def prepare(self):
        # by lozanovvv_
        """Скачивает и загружает голос под язык программы."""
        if self.cfg["voice"] not in ("off", "system"):
            self.speaker.ask("", words.now == "en", "")

    def _system(self, text):
        """Встроенный голос системы под язык текста."""
        if sys.platform == "darwin":
            yield self._mac(text)
            return
        if sys.platform != "win32":
            # by lozanovvv_
            raise RuntimeError("в этой системе нет своего голоса")
        import comtypes.client as com
        if self.windows is None:
            self.windows = com.CreateObject("SAPI.SpVoice")
        lang = "409" if is_english(text) else "419"
        found = self.windows.GetVoices(f"Language={lang}", "")
        if not found.Count:
            raise RuntimeError("в Windows нет голоса для этого языка")
        self.windows.Voice = found.Item(0)
        memory = com.CreateObject("SAPI.SpMemoryStream")
        # by lozanovvv_
        memory.Format.Type = 22                         # 22 кГц, 16 бит, моно
        self.windows.AudioOutputStream = memory
        self.windows.Speak(text, 0)
        raw = np.frombuffer(bytes(bytearray(memory.GetData())), np.int16)
        yield 22050, raw.astype(np.float32) / 32768

    @staticmethod
    def _mac(text):
        """say выбирает голос сам, нам нужен русский или английский."""
        with tempfile.TemporaryDirectory() as tmp:
            # by lozanovvv_
            file = Path(tmp) / "say.wav"
            base = ["say", "-o", str(file), "--file-format=WAVE", "--data-format=LEI16@22050"]
            voice = "Samantha" if is_english(text) else "Milena"
            if subprocess.run([*base, "-v", voice, "--", text], capture_output=True).returncode:
                raise RuntimeError(f"голос {voice} не установлен в настройках Mac")
            with wave.open(str(file)) as w:
                raw = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        return 22050, raw.astype(np.float32) / 32768

    def _sound(self, text):
        # by lozanovvv_
        """Куски звука по мере готовности: первая фраза звучит, пока готовится вторая."""
        name = self.cfg["voice"]
        if name == "system":
            yield from self._system(text)
            return
        english = is_english(text)
        who = ENGLISH[name] if english else name
        for part in reading.sentences(text if english else reading.russian(text)):
            yield self.speaker.ask(who, english, part)

    # by lozanovvv_
    # --- звучание ---
    def run(self):
        if sys.platform == "win32":
            sys.coinit_flags = 0    # тот же режим COM, что и в eyes
            import comtypes
            try:
                comtypes.CoInitializeEx(0)
            except OSError:         # этот поток уже подготовлен
                pass
        self.warm()
        # by lozanovvv_
        while True:
            try:
                turn, text = self.queue.get(timeout=IDLE)
            except queue.Empty:
                self.speaker.close()
                continue
            if not text:
                try:
                    self.prepare()
                except Exception as e:
                    # by lozanovvv_
                    log.warning("voice: %r", e)
                continue
            if turn != self.turn:
                continue
            try:
                self._play(turn, self._sound(text))
            except Exception as e:
                log.warning("voice failed: %r", e)
                self.status(f"Голос не сработал: {e}. Ответы видны на экране.")

    # by lozanovvv_
    def _play(self, turn, sound):
        import sounddevice as sd
        stream = None
        try:
            for rate, audio in sound:
                if stream is None:
                    if turn != self.turn or self.taken():
                        return      # человек уже говорит, не перебиваем
                    self.sounding = True
                    stream = sd.OutputStream(samplerate=rate, channels=1, dtype="float32")
                    # by lozanovvv_
                    stream.start()
                for i in range(0, len(audio), 1024):
                    if turn != self.turn:
                        stream.abort()
                        return
                    part = np.asarray(audio[i:i + 1024], np.float32) * 0.8
                    self.on_level(min(1.0, float(np.sqrt(np.mean(part * part))) * 4))
                    stream.write(part.reshape(-1, 1))
            if stream:
                stream.stop()       # дождаться последних звуков
        # by lozanovvv_
        finally:
            if stream:
                stream.close()
                self.quiet_from = time.monotonic() + 0.25       # эхо комнаты
            self.sounding = False
            self.on_level(0.0)
