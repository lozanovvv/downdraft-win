"""Отдельный процесс, который говорит: python -m downdraft.speaker.

Модели голоса живут не в самой программе: их сбой её не уронит, а память вернётся системе,
когда программа долго молчит. По строке запроса отвечает строкой JSON и звуком за ней.
"""
import hashlib
import importlib.util
import json
import os
import subprocess
# by lozanovvv_
import sys
import urllib.request

HIDDEN = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
RUSSIAN = "https://models.silero.ai/models/tts/ru/v5_6_ru.pt"
SHA = "04cc9b1d08ce38bcaa9d02c488d80d3e6806d17f7eaa7c95982f36a3cbf50b2e"
MB = 1 << 20


def need(module, package):
    # by lozanovvv_
    """Ставит движок при первом обращении к голосу."""
    if importlib.util.find_spec(module) is None:
        from pathlib import Path
        exe = Path(sys.executable)
        if sys.platform == "win32":
            exe = exe.with_name("python.exe")
        subprocess.run([str(exe), "-m", "pip", "install", package], check=True,
                       stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **HIDDEN)
        importlib.invalidate_caches()

# by lozanovvv_

class Russian:
    """Silero 5.6: обучен на русском, сам ставит ударения и различает вопросы."""

    def __init__(self, folder, notice):
        file = folder / "v5_6_ru.pt"
        if importlib.util.find_spec("torch") is None or not file.exists():
            notice("Скачиваю русский голос, около 270 МБ. Один раз.")
        need("torch", "torch>=2.2,<3")
        if not file.exists():
            # by lozanovvv_
            self.fetch(file)
        import torch
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        with open(file, "rb") as f:         # файл умеет исполнять код, поэтому сверяем каждый раз
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
                file.unlink(missing_ok=True)
                raise RuntimeError("файл голоса повреждён, скачаю его заново при следующем ответе")
        self.model = torch.package.PackageImporter(str(file)).load_pickle("tts_models", "model")
        self.model.to("cpu")

    # by lozanovvv_
    @staticmethod
    def fetch(file):
        file.parent.mkdir(parents=True, exist_ok=True)
        part, total = file.with_suffix(".part"), hashlib.sha256()
        with urllib.request.urlopen(RUSSIAN, timeout=60) as r, open(part, "wb") as f:
            while block := r.read(MB):
                total.update(block)
                f.write(block)
        if total.hexdigest() != SHA:
            part.unlink()
            # by lozanovvv_
            raise RuntimeError("контрольная сумма голоса не совпала, файл не использован")
        part.replace(file)

    def say(self, who, text):
        return 48000, self.model.apply_tts(text=text, speaker=who, sample_rate=48000).numpy()


class English:
    """Supertonic 3."""

    # by lozanovvv_
    def __init__(self, folder, notice):
        home = folder / "supertonic3"
        if importlib.util.find_spec("supertonic") is None or not (home / "onnx").exists():
            notice("Скачиваю английский голос, около 400 МБ. Один раз.")
        need("supertonic", "supertonic==1.3.1")
        os.environ["SUPERTONIC_CACHE_DIR"] = str(home)
        from supertonic import TTS
        self.tts, self.styles = TTS(auto_download=True), {}

    def say(self, who, text):
        # by lozanovvv_
        if who not in self.styles:
            self.styles[who] = self.tts.get_voice_style(who)
        sound, _ = self.tts.synthesize(text, voice_style=self.styles[who], lang="en",
                                       total_steps=6)
        return self.tts.sample_rate, sound.ravel()


def main():
    from .config import BASE
    pipe = os.fdopen(os.dup(1), "wb")
    # by lozanovvv_
    os.dup2(2, 1)                   # чужие print не должны попасть в ответ
    voices = {}

    def answer(head, body=b""):
        pipe.write(json.dumps(head).encode() + b"\n" + body)
        pipe.flush()
    for line in sys.stdin.buffer:
        try:
            ask = json.loads(line)
            kind = English if ask["english"] else Russian
            # by lozanovvv_
            if kind not in voices:
                voices[kind] = kind(BASE / "voices", lambda t: answer({"notice": t}))
            if not ask["text"]:         # просили только подготовиться
                answer({"rate": 0, "size": 0})
                continue
            import numpy as np
            rate, sound = voices[kind].say(ask["who"], ask["text"])
            body = np.asarray(sound, np.float32).tobytes()
            answer({"rate": int(rate), "size": len(body)}, body)
        except Exception as e:
            # by lozanovvv_
            answer({"error": str(e)[:300] or type(e).__name__})


if __name__ == "__main__":
    main()
