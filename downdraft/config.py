"""Настройки, журнал и автозапуск."""
import json
import logging
import logging.handlers
import os
import sys
from pathlib import Path

APP = "Downdraft"
MAC = sys.platform == "darwin"
# by lozanovvv_
BASE = (Path.home() / "Library/Application Support" if MAC
        else Path(os.environ.get("APPDATA") or Path.home() / ".config")) / APP
FILE = BASE / "config.json"

DEFAULTS = {
    "hotkey": "ctrl+shift+space",
    "engine": "claude",        # claude | codex | gemini | openrouter | ollama
    "backup": [],              # запасные ИИ по порядку
    "mode": "normal",          # модель: fast | normal | smart
    "think": "auto",           # auto | off | some | deep: сколько модель размышляет
    # by lozanovvv_
    "hearing": "exact",        # fast | exact | max: точность распознавания речи
    "language": "auto",        # auto | ru | en
    "pace": "normal",          # slow | normal | fast
    "voice": "dmitri",         # off | dmitri | denis | ruslan | irina | system
    "whisper": "auto",         # auto | large-v3-turbo | small | base
    "microphone": None,
    "autostart": True,
    "talk": "open",            # open: слушает всегда | button: только по кнопке
    "talk_key": "ropt" if MAC else "f8",      # f8 | f9 | mouse4 | mouse5 | ropt
    "allow_all": False,        # не спрашивать разрешения, кроме оплаты
    # by lozanovvv_
    "on_stream": True,         # видно в Discord, OBS и на записях экрана
    "mic_idle_minutes": 5,
}
MODES = ("fast", "normal", "smart")
ENGINES = ("claude", "codex", "gemini", "openrouter", "ollama")
THINK = ("auto", "off", "some", "deep")
VOICES = ("off", "dmitri", "denis", "ruslan", "irina", "system")
HEARING = ("fast", "exact", "max")
log = logging.getLogger("downdraft")

# by lozanovvv_

def setup_logging():
    BASE.mkdir(parents=True, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(
        BASE / "downdraft.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)
    # pythonw запускает программу без консоли, поэтому print должен куда-то идти
    if sys.stdout is None:
        # by lozanovvv_
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


class Config(dict):
    def __init__(self):
        super().__init__(DEFAULTS)
        try:
            saved = json.loads(FILE.read_text(encoding="utf-8"))
            # by lozanovvv_
            self.update({k: v for k, v in saved.items() if k in DEFAULTS})
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as e:
            log.warning("config unreadable, using defaults: %s", e)
        if self["mode"] not in MODES:
            self["mode"] = "normal"
        if self["think"] not in THINK:
            self["think"] = "auto"
        if self["voice"] not in VOICES:
            # by lozanovvv_
            self["voice"] = "dmitri"
        if self["hearing"] not in HEARING:
            self["hearing"] = "exact"
        if self["talk"] not in ("open", "button"):
            self["talk"] = "open"
        if self["talk_key"] not in ("f8", "f9", "mouse4", "mouse5", *(["ropt"] if MAC else [])):
            self["talk_key"] = DEFAULTS["talk_key"]
        self["allow_all"] = self["allow_all"] is True
        if self["engine"] not in ENGINES:
            self["engine"] = "claude"
        # by lozanovvv_
        spare = self["backup"] if isinstance(self["backup"], list) else []
        self["backup"] = [n for n in dict.fromkeys(map(str, spare)) if n in ENGINES]

    def save(self):
        BASE.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, FILE)


# by lozanovvv_
def set_autostart(on: bool):
    if MAC:
        from . import win
        win.set_autostart(on)
        return
    if sys.platform != "win32":
        return
    import winreg
    path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
        # by lozanovvv_
        if on:
            exe = Path(sys.executable).with_name("pythonw.exe")
            script = Path(__file__).resolve().parent.parent / "Downdraft.pyw"
            winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, f'"{exe}" "{script}" --hidden')
        else:
            try:
                winreg.DeleteValue(key, APP)
            except FileNotFoundError:
                pass
