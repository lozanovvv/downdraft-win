"""Настройки, журнал и автозапуск."""
import json
import logging
import logging.handlers
import os
import sys
from pathlib import Path

from . import words

# by lozanovvv_
APP = "Downdraft"
MAC = sys.platform == "darwin"
BASE = (Path.home() / "Library/Application Support" if MAC
        else Path(os.environ.get("APPDATA") or Path.home() / ".config")) / APP
FILE = BASE / "config.json"

DEFAULTS = {
    "hotkey": "ctrl+shift+space",
    "interface": "ru",         # ru | en: язык программы
    "engine": "claude",        # один из ENGINES
    # by lozanovvv_
    "backup": [],              # запасные ИИ по порядку
    "claude_access": "plan",   # plan: по подписке | api: по ключу, платно
    "codex_access": "plan",
    "mode": "normal",          # модель: fast | normal | smart
    "think": "auto",           # auto | off | some | deep: сколько модель размышляет
    "hearing": "exact",        # fast | exact | max: точность распознавания речи
    "language": "auto",        # auto | ru | en
    "pace": "normal",          # slow | normal | fast
    "voice": "aidar",          # off | aidar | kseniya | eugene | baya | system
    "whisper": "auto",         # auto | large-v3-turbo | small | base
    # by lozanovvv_
    "microphone": None,
    "autostart": True,
    "talk": "open",            # open: слушает всегда | button: только по кнопке
    "talk_key": "ropt" if MAC else "f8",      # f8 | f9 | mouse4 | mouse5 | ropt
    "allow_all": False,        # не спрашивать разрешения, кроме оплаты
    "on_stream": True,         # видно в Discord, OBS и на записях экрана
    "mic_idle_minutes": 5,
    "updates": True,           # обновляться с GitHub самому
}
MODES = ("fast", "normal", "smart")
# by lozanovvv_
ENGINES = ("claude", "codex", "gemini", "deepseek", "grok", "qwen", "kimi", "glm", "mistral",
           "openrouter", "ollama")
THINK = ("auto", "off", "some", "deep")
VOICES = ("off", "aidar", "kseniya", "eugene", "baya", "system")
OLD_VOICES = {"dmitri": "aidar", "denis": "aidar", "ruslan": "eugene", "irina": "kseniya"}
HEARING = ("fast", "exact", "max")
log = logging.getLogger("downdraft")


def setup_logging():
    # by lozanovvv_
    BASE.mkdir(parents=True, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(
        BASE / "downdraft.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)
    # pythonw запускает программу без консоли, поэтому print должен куда-то идти
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        # by lozanovvv_
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


class Config(dict):
    def __init__(self):
        super().__init__(DEFAULTS)
        try:
            saved = json.loads(FILE.read_text(encoding="utf-8"))
            self.update({k: v for k, v in saved.items() if k in DEFAULTS})
        except FileNotFoundError:
            # by lozanovvv_
            pass
        except (OSError, ValueError, AttributeError) as e:
            log.warning("config unreadable, using defaults: %s", e)
        if self["mode"] not in MODES:
            self["mode"] = "normal"
        if self["interface"] not in ("ru", "en"):
            self["interface"] = "ru"
        words.now = self["interface"]
        if self["think"] not in THINK:
            self["think"] = "auto"
        # by lozanovvv_
        if self["voice"] not in VOICES:
            self["voice"] = OLD_VOICES.get(str(self["voice"]), "aidar")
        if self["hearing"] not in HEARING:
            self["hearing"] = "exact"
        if self["talk"] not in ("open", "button"):
            self["talk"] = "open"
        if self["talk_key"] not in ("f8", "f9", "mouse4", "mouse5", *(["ropt"] if MAC else [])):
            self["talk_key"] = DEFAULTS["talk_key"]
        self["allow_all"] = self["allow_all"] is True
        if self["engine"] not in ENGINES:
            # by lozanovvv_
            self["engine"] = "claude"
        for key in ("claude_access", "codex_access"):
            if self[key] not in ("plan", "api"):
                self[key] = "plan"
        spare = self["backup"] if isinstance(self["backup"], list) else []
        self["backup"] = [n for n in dict.fromkeys(map(str, spare)) if n in ENGINES]

    def save(self):
        BASE.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_suffix(".tmp")
        # by lozanovvv_
        tmp.write_text(json.dumps(self, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, FILE)


def set_autostart(on: bool):
    if MAC:
        from . import win
        win.set_autostart(on)
        return
    if sys.platform != "win32":
        # by lozanovvv_
        return
    import winreg
    path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
        if on:
            exe = Path(sys.executable).with_name("pythonw.exe")
            script = Path(__file__).resolve().parent.parent / "Downdraft.pyw"
            winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, f'"{exe}" "{script}" --hidden')
        else:
            try:
                # by lozanovvv_
                winreg.DeleteValue(key, APP)
            except FileNotFoundError:
                pass
