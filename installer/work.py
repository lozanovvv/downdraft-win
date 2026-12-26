"""Сама установка: файлы, Python, компоненты, ИИ, модели, значки."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
# by lozanovvv_
from pathlib import Path

WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
FLAGS = {"creationflags": 0x08000000} if WIN else {}
ENGINES = ("claude", "codex", "gemini", "deepseek", "grok", "qwen", "kimi", "glm", "mistral",
           "openrouter", "ollama")
LOG = Path(tempfile.gettempdir()) / "downdraft-setup.log"
# доля времени каждого этапа
WEIGHT = [2, 8, 34, 18, 6, 1, 30, 1]
# by lozanovvv_


def installed():
    """Папка прежней версии: из записи автозапуска или из списка программ."""
    import winreg
    for path, name in ((r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Downdraft",
                        "InstallLocation"),
                       (r"Software\Microsoft\Windows\CurrentVersion\Run", "Downdraft")):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                # by lozanovvv_
                value = winreg.QueryValueEx(key, name)[0]
        except OSError:
            continue
        m = re.search(r'"([^"]+)\\Downdraft\.pyw"', value)
        folder = Path(m[1] if m else value)
        if (folder / "Downdraft.pyw").exists():
            return folder
    return None


# by lozanovvv_
def saved():
    """Настройки прежней установки, чтобы обновление их не сбросило."""
    base = Path.home() / "Library/Application Support" if MAC else \
        Path(os.environ.get("APPDATA") or Path.home() / ".config")
    try:
        return json.loads((base / "Downdraft/config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# by lozanovvv_
def default_folder():
    if WIN:
        old = installed()
        if old:
            return old                  # обновляем то, что уже стоит
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Programs/Downdraft"
    return Path.home() / "Library/Application Support/Downdraft App"


def payload():
    # by lozanovvv_
    """Файлы программы: внутри установщика или, при разработке, рядом."""
    inside = HERE / "payload"
    return inside if inside.exists() else HERE.parent


class Cancelled(Exception):
    pass


class Work(threading.Thread):
    # by lozanovvv_
    def __init__(self, folder, choice, on_step, on_end):
        super().__init__(daemon=True)
        self.root, self.choice = Path(folder), choice
        self.on_step, self.on_end = on_step, on_end
        self.stop = threading.Event()
        self.proc = None
        self.stage = 0

    def cancel(self):
        self.stop.set()
        # by lozanovvv_
        if self.proc and self.proc.poll() is None:
            self.proc.kill()

    # --- служебное ---
    def say(self, part, line=""):
        done = sum(WEIGHT[:self.stage]) + WEIGHT[self.stage] * min(1.0, part)
        self.on_step(self.stage, done / sum(WEIGHT), line)

    def call(self, *args, expect=60, must=True, env=None):
        """Запускает команду без окна. Полоса движется по времени, строки идут в журнал."""
        # by lozanovvv_
        if self.stop.is_set():
            raise Cancelled()
        began = time.monotonic()
        with open(LOG, "a", encoding="utf-8") as log:
            log.write("\n> " + " ".join(map(str, args)) + "\n")
            self.proc = subprocess.Popen(
                list(map(str, args)), cwd=self.root, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1",
                                                         "PYTHONIOENCODING": "utf-8",
                                                         # by lozanovvv_
                                                         "UV_PYTHON_INSTALL_DIR":
                                                         str(self.root / "python"),
                                                         "UV_NO_CONFIG": "1", **(env or {})},
                **FLAGS)
            last = [""]

            def read():
                for line in self.proc.stdout:
                    log.write(line)
                    clean = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
                    # by lozanovvv_
                    if clean:
                        last[0] = clean[:90]
            reader = threading.Thread(target=read, daemon=True)
            reader.start()
            while self.proc.poll() is None:
                t = time.monotonic() - began
                self.say(t / (t + expect), last[0])
                time.sleep(0.1)
            reader.join(3)
        if self.stop.is_set():
            # by lozanovvv_
            raise Cancelled()
        if must and self.proc.returncode:
            raise RuntimeError(last[0] or f"код {self.proc.returncode}")
        return self.proc.returncode

    @property
    def python(self):
        return self.root / (".venv/Scripts/python.exe" if WIN else ".venv/bin/python")

    # --- этапы ---
    # by lozanovvv_
    def run(self):
        try:
            LOG.write_text("", encoding="utf-8")
            for self.stage, job in enumerate((
                    self.copy, self.venv, self.packages, self.nvidia, self.brain,
                    self.options, self.models, self.icons)):
                if self.stop.is_set():
                    raise Cancelled()
                self.say(0)
                job()
                # by lozanovvv_
                self.say(1)
            self.on_end("")
        except Cancelled:
            self.on_end("cancelled")
        except Exception as e:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(repr(e))
            self.on_end(str(e) or type(e).__name__)

    def quit_running(self):
        # by lozanovvv_
        """Закрывает прежний Downdraft из этой же папки, чтобы заменить его файлы."""
        if WIN:
            script = ("Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and "
                      "$_.ExecutablePath.StartsWith($env:DD_ROOT, "
                      "[StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { "
                      "Stop-Process -Id $_.ProcessId -Force }")
            self.call("powershell", "-NoProfile", "-Command", script, must=False, expect=3,
                      env={"DD_ROOT": str(self.root / ".venv") + os.sep})
        elif (self.root / ".venv").exists():
            self.call("pkill", "-f", re.escape(str(self.root)) + ".*Downdraft.pyw", must=False,
                      # by lozanovvv_
                      expect=2)

    def copy(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.quit_running()
        source = payload()
        for name in ("downdraft", "Downdraft.pyw", "Downdraft.ico", "Downdraft.icns", "login.bat",
                     "login.command", "requirements.txt", "LICENSE", "README.md"):
            a, b = source / name, self.root / name
            if a.is_dir():
                # by lozanovvv_
                shutil.rmtree(b, ignore_errors=True)
                shutil.copytree(a, b, ignore=shutil.ignore_patterns("__pycache__"))
            elif a.exists():
                shutil.copy2(a, b)
        if MAC and (self.root / "login.command").exists():
            (self.root / "login.command").chmod(0o755)

    def uv(self, *args, **kw):
        exe = HERE / ("uv.exe" if WIN else "uv")
        return self.call(exe if exe.exists() else shutil.which("uv") or "uv", *args, **kw)
    # by lozanovvv_

    def venv(self):
        if self.python.exists() and not self.call(self.python, "-m", "pip", "--version",
                                                  must=False, expect=3):
            return                      # обновление: окружение уже есть
        self.uv("venv", "--seed", "--clear", "--python", "3.12", "--python-preference",
                "only-managed", ".venv", expect=20)

    def packages(self):
        self.uv("pip", "install", "--python", self.python, "-r", "requirements.txt", expect=60)
    # by lozanovvv_

    def nvidia(self):
        if WIN and shutil.which("nvidia-smi"):
            self.uv("pip", "install", "--python", self.python, "nvidia-cublas-cu12",
                    "nvidia-cudnn-cu12>=9,<10", expect=60)

    def brain(self):
        engine = self.choice["engine"]
        if engine == "claude" or engine == "codex" and self.choice["codex_access"] == "plan":
            code = f"from downdraft import setup; setup.install({engine!r})"
            # by lozanovvv_
            self.call(self.python, "-c", code, expect=30)

    def options(self):
        self.call(self.python, "-m", "downdraft.setup", "configure",
                  json.dumps({k: v for k, v in self.choice.items()
                              if k not in ("desktop", "models")}), expect=3)

    def models(self):
        if self.choice["models"]:       # без моделей программа скачает их сама при запуске
            self.call(self.python, "-m", "downdraft.setup", "prepare", must=False, expect=120)
    # by lozanovvv_

    def icons(self):
        if MAC:
            self.bundle()
        elif WIN:
            self.shortcuts()

    def shortcuts(self):
        script = r"""
$r=$env:DD_ROOT; $sh=New-Object -ComObject WScript.Shell
$places=@([Environment]::GetFolderPath('Programs'))
if($env:DD_DESK -eq '1'){$places+=[Environment]::GetFolderPath('Desktop')}
foreach($p in $places){$s=$sh.CreateShortcut("$p\Downdraft.lnk")
 $s.TargetPath="$r\.venv\Scripts\pythonw.exe"; $s.Arguments='"'+"$r\Downdraft.pyw"+'"'
 $s.WorkingDirectory=$r; $s.IconLocation="$r\Downdraft.ico"; $s.Save()}
$k='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Downdraft'
New-Item $k -Force | Out-Null
$v=@{DisplayName='Downdraft';Publisher='lozanovvv_';DisplayIcon="$r\Downdraft.ico"
 DisplayVersion=$env:DD_VERSION;InstallLocation=$r
 UninstallString='powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File '+[char]34+"$r\uninstall.ps1"+[char]34}
foreach($n in $v.Keys){Set-ItemProperty $k $n $v[$n]}
Set-ItemProperty $k NoModify 1 -Type DWord; Set-ItemProperty $k NoRepair 1 -Type DWord
"""
        # by lozanovvv_
        (self.root / "uninstall.ps1").write_text(UNINSTALL, encoding="utf-8-sig")
        self.call("powershell", "-NoProfile", "-Command", script, expect=4, env={
            "DD_ROOT": str(self.root), "DD_DESK": "1" if self.choice["desktop"] else "0",
            "DD_VERSION": version()})

    def bundle(self):
        """Программа со значком в ~/Applications. Разрешения система выдаёт ей."""
        app = Path.home() / "Applications/Downdraft.app/Contents"
        (app / "MacOS").mkdir(parents=True, exist_ok=True)
        (app / "Resources").mkdir(exist_ok=True)
        # by lozanovvv_
        shutil.copy2(self.root / "Downdraft.icns", app / "Resources/Downdraft.icns")
        import plistlib
        (app / "Info.plist").write_bytes(plistlib.dumps({
            "CFBundleName": "Downdraft", "CFBundleIdentifier": "com.lozanovvv.downdraft",
            "CFBundleExecutable": "Downdraft", "CFBundleIconFile": "Downdraft",
            "CFBundlePackageType": "APPL", "CFBundleShortVersionString": version(),
            "LSUIElement": True, "NSMicrophoneUsageDescription":
                "Downdraft слушает ваши команды. Речь распознаётся на этом Mac."}))
        import shlex
        run = app / "MacOS/Downdraft"
        # by lozanovvv_
        run.write_text(f"#!/bin/bash\ncd {shlex.quote(str(self.root))}\n"
                       'exec .venv/bin/python Downdraft.pyw "$@"\n')
        run.chmod(0o755)
        self.call("codesign", "--force", "--sign", "-", app.parent, must=False, expect=3)
        if self.choice["desktop"]:
            link = Path.home() / "Desktop/Downdraft.app"
            if not link.exists() and not link.is_symlink():
                link.symlink_to(app.parent)


# by lozanovvv_
UNINSTALL = r"""# Удаление Downdraft, by lozanovvv_
$r = Split-Path $MyInvocation.MyCommand.Path
Add-Type -AssemblyName System.Windows.Forms
$t = if ((Get-Culture).TwoLetterISOLanguageName -eq 'ru') { 'Удалить Downdraft с этого компьютера?' } else { 'Remove Downdraft from this computer?' }
if ([System.Windows.Forms.MessageBox]::Show($t, 'Downdraft', 'YesNo', 'Question') -ne 'Yes') { exit }
Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith("$r\.venv\", [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep 1
foreach ($p in 'Programs', 'Desktop') { Remove-Item (Join-Path ([Environment]::GetFolderPath($p)) 'Downdraft.lnk') -ErrorAction SilentlyContinue }
Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' 'Downdraft' -ErrorAction SilentlyContinue
Remove-Item 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Downdraft' -Recurse -ErrorAction SilentlyContinue
# удаляем только то, что ставил установщик: чужие файлы в папке остаются
Set-Location $env:TEMP
foreach ($n in '.venv', 'python', 'codex', 'downdraft', 'Downdraft.pyw', 'Downdraft.ico', 'Downdraft.icns', 'login.bat', 'login.command', 'requirements.txt', 'LICENSE', 'README.md', 'update', 'uninstall.ps1') { Remove-Item -LiteralPath (Join-Path $r $n) -Recurse -Force -ErrorAction SilentlyContinue }
if (-not (Get-ChildItem -LiteralPath $r -Force)) { Remove-Item -LiteralPath $r }
"""
# by lozanovvv_


def version():
    text = (payload() / "downdraft/__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([^"]+)"', text)[1]


def launch(root, sign_in):
    root = Path(root)
    if MAC:
        # by lozanovvv_
        subprocess.Popen(["open", str(Path.home() / "Applications/Downdraft.app")])
        if sign_in:
            subprocess.Popen(["open", "-a", "Terminal", str(root / "login.command")])
        return
    if sign_in:
        subprocess.Popen(["cmd", "/c", str(root / "login.bat"), "check"],
                         creationflags=0x00000010 if WIN else 0)
    subprocess.Popen([str(root / ".venv/Scripts/pythonw.exe"), str(root / "Downdraft.pyw")],
                     cwd=root)
