"""Установка «мозга»: python -m downdraft.setup claude | codex | login."""
import base64
import hashlib
import importlib.util
import json
import platform
import subprocess
import sys
import tarfile
import tempfile
# by lozanovvv_
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODEX = "0.180.0"           # проверенная версия: протокол Codex между версиями меняется
FOLDER = ROOT / "codex"
NAMES = {"claude": "Claude", "codex": "Codex", "gemini": "Gemini",
         "openrouter": "OpenRouter", "ollama": "Ollama"}

# by lozanovvv_

def _platform():
    chip = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    return f"{ {'win32': 'win32', 'darwin': 'darwin'}.get(sys.platform, 'linux')}-{chip}"


def codex_path():
    exe = "codex.exe" if sys.platform == "win32" else "codex"
    return next(iter(sorted((FOLDER / CODEX).glob(f"**/bin/{exe}"))), None)

# by lozanovvv_

def installed(engine):
    if engine == "codex":
        return codex_path() is not None
    if engine != "claude":
        return True                 # работает через интернет или уже стоит на ПК
    return importlib.util.find_spec("claude_agent_sdk") is not None


def get_codex():
    # by lozanovvv_
    """Скачивает официальный пакет OpenAI и сверяет контрольную сумму."""
    url = f"https://registry.npmjs.org/@openai/codex/{CODEX}-{_platform()}"
    with urllib.request.urlopen(url, timeout=60) as r:
        dist = json.load(r)["dist"]
    kind, want = dist["integrity"].split("-", 1)
    if kind != "sha512" or not dist["tarball"].startswith("https://registry.npmjs.org/"):
        raise RuntimeError("неожиданный источник Codex")
    total = hashlib.sha512()
    FOLDER.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=FOLDER, ignore_cleanup_errors=True) as tmp:
        # by lozanovvv_
        pack = Path(tmp) / "codex.tgz"
        with urllib.request.urlopen(dist["tarball"], timeout=60) as r, open(pack, "wb") as f:
            while block := r.read(1 << 20):
                total.update(block)
                f.write(block)
        if base64.b64encode(total.digest()).decode() != want:
            raise RuntimeError("контрольная сумма Codex не совпала, файл не использован")
        with tarfile.open(pack) as t:
            t.extractall(Path(tmp) / "new", filter="data")
        (Path(tmp) / "new").replace(FOLDER / CODEX)
# by lozanovvv_


def install(engine):
    if installed(engine):
        return
    if engine == "codex":
        get_codex()
    else:
        exe = Path(sys.executable).with_name(
            "python.exe" if sys.platform == "win32" else Path(sys.executable).name)
        # by lozanovvv_
        subprocess.run([str(exe), "-m", "pip", "install", "claude-agent-sdk>=0.2.192"],
                       check=True, creationflags=0x08000000 if sys.platform == "win32" else 0)
        importlib.invalidate_caches()


def install_voice(notice):
    """Движок голоса Piper. У новых установок уже есть, у старых ставится при первом ответе."""
    if importlib.util.find_spec("piper_tts") is None:
        notice()
        exe = Path(sys.executable).with_name(
            # by lozanovvv_
            "python.exe" if sys.platform == "win32" else Path(sys.executable).name)
        subprocess.run([str(exe), "-m", "pip", "install", "piper-tts>=1.9,<2"], check=True,
                       creationflags=0x08000000 if sys.platform == "win32" else 0)
        importlib.invalidate_caches()


def open_login(root):
    if sys.platform == "darwin":
        subprocess.run(["open", "-a", "Terminal", str(root / "login.command")], check=False)
        import claude_agent_sdk
        # by lozanovvv_
        exe = Path(claude_agent_sdk.__file__).parent / "_bundled" / "claude"
        for _ in range(100):            # ждём до пяти минут, пока человек войдёт
            time.sleep(3)
            if subprocess.run([str(exe), "auth", "status"], capture_output=True).returncode == 0:
                return
        raise RuntimeError("login failed: time is over")
    subprocess.run(["cmd", "/c", str(root / "login.bat")],
                   creationflags=subprocess.CREATE_NEW_CONSOLE, check=False)


# by lozanovvv_
def configure(values):
    """Настройки из установщика. Незнакомые ключи и значения отбрасываются."""
    from . import config
    cfg = config.Config()
    cfg.update({k: v for k, v in values.items() if k in config.DEFAULTS})
    cfg.save()
    fresh = config.Config()         # проверяет значения
    fresh.save()
    config.set_autostart(fresh["autostart"])

# by lozanovvv_

def prepare():
    """Скачивает модель речи и голос заранее, чтобы первый запуск не ждал."""
    from . import config, ears, mouth
    cfg = config.Config()
    ears.Recognizer(cfg, print).load()
    if cfg["voice"] not in ("off", "system"):
        mouth.Mouth(cfg, lambda v: None, print)._load(cfg["voice"])


# by lozanovvv_
if __name__ == "__main__":
    if sys.argv[1] == "configure":
        configure(json.loads(sys.argv[2]))
        sys.exit()
    if sys.argv[1] == "prepare":
        prepare()
        sys.exit()
    from .config import Config
    engine = sys.argv[1]
    if engine not in ("claude", "codex"):
        # by lozanovvv_
        sys.exit("claude или codex")
    print(f" Скачиваю {NAMES[engine]}.")
    install(engine)
    cfg = Config()
    cfg["engine"] = engine
    cfg.save()
    print(f" {NAMES[engine]} готов.")
