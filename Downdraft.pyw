"""Запуск Downdraft и замена файлов скачанным обновлением."""
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / "update"
# by lozanovvv_
sys.path.insert(0, str(ROOT))


def _python():
    """Без окна консоли, но с обычным python: pip он нужен."""
    exe = Path(sys.executable)
    return str(exe.with_name("python.exe") if sys.platform == "win32" else exe)


def _swap(source, saved):
    # by lozanovvv_
    """Кладёт файлы из source на место, прежние складывает в saved."""
    for item in sorted(source.iterdir()):
        old = ROOT / item.name
        if old.exists():
            shutil.move(str(old), str(saved / item.name))
        shutil.move(str(item), str(old))


def apply_update():
    """Ставит скачанное обновление. При любой ошибке возвращает прежние файлы."""
    # by lozanovvv_
    if not (STAGE / "ready").exists():
        return
    saved, new = STAGE / "old", STAGE / "new"
    (STAGE / "ready").unlink()      # вторая попытка со сломанным обновлением не нужна
    shutil.rmtree(saved, ignore_errors=True)
    saved.mkdir()
    needs = ROOT / "requirements.txt"
    before = needs.read_bytes() if needs.exists() else b""
    try:
        after = (new / "requirements.txt").read_bytes()
        # by lozanovvv_
        if after != before:
            subprocess.run([_python(), "-m", "pip", "install", "-q", "-r",
                            str(new / "requirements.txt")], check=True,
                           creationflags=0x08000000 if sys.platform == "win32" else 0)
        _swap(new, saved)
        (STAGE / "trial").touch()   # программа удалит метку, когда поработает исправно
    except Exception:
        restore()


# by lozanovvv_
def restore():
    """Возвращает версию, которая работала до обновления."""
    saved = STAGE / "old"
    (STAGE / "trial").unlink(missing_ok=True)
    if not saved.exists():
        return False
    for item in list(saved.iterdir()):
        now = ROOT / item.name
        if now.is_dir():
            shutil.rmtree(now, ignore_errors=True)
        # by lozanovvv_
        elif now.exists():
            now.unlink()
        shutil.move(str(item), str(now))
    return True


def complain(text):
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "Downdraft: ошибка запуска", 0x10)
    # by lozanovvv_
    else:
        subprocess.run(["osascript", "-e", 'on run a\ndisplay alert "Downdraft: ошибка '
                        'запуска" message (item 1 of a)\nend run', text], check=False)


if __name__ == "__main__":
    if (STAGE / "trial").exists():  # прошлый запуск новой версии оборвался
        restore()
    if "--wait" in sys.argv:        # прежний экземпляр ещё закрывается
        import time
        # by lozanovvv_
        time.sleep(3)
    apply_update()
    try:
        from downdraft.app import main
        code = main()
    except Exception:
        text = traceback.format_exc()[-1500:]
        if (STAGE / "trial").exists() and restore():
            subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--wait"], cwd=ROOT)
        else:
            # by lozanovvv_
            complain(text)
        code = 1
    os._exit(code or 0)
