"""Запуск Downdraft."""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    try:
        from downdraft.app import main
        # by lozanovvv_
        code = main()
    except Exception:
        text = traceback.format_exc()[-1500:]
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, "Downdraft: ошибка запуска", 0x10)
        else:
            import subprocess
            # by lozanovvv_
            subprocess.run(["osascript", "-e", 'on run a\ndisplay alert "Downdraft: ошибка '
                            'запуска" message (item 1 of a)\nend run', text], check=False)
        code = 1
    os._exit(code or 0)
