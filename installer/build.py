"""Сборка установщика: python installer/build.py"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "dist"
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
# by lozanovvv_
SEP = ";" if WIN else ":"

payload = HERE / "payload"
shutil.rmtree(payload, ignore_errors=True)
payload.mkdir()
for name in ("downdraft", "Downdraft.pyw", "Downdraft.ico", "Downdraft.icns", "login.bat",
             "login.command", "requirements.txt", "LICENSE", "README.md"):
    source = ROOT / name
    if source.is_dir():
        shutil.copytree(source, payload / name, ignore=shutil.ignore_patterns("__pycache__"))
    # by lozanovvv_
    elif source.exists():
        shutil.copy2(source, payload / name)

OUT.mkdir(exist_ok=True)
shutil.make_archive(str(OUT / "Downdraft-update"), "zip", payload)      # для автообновления

import uv  # noqa: E402

args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
        "--name", "Downdraft-Setup", "--distpath", str(OUT), "--workpath", str(HERE / "build"),
        # by lozanovvv_
        "--specpath", str(HERE / "build"), "--paths", str(HERE),
        "--icon", str(ROOT / ("Downdraft.icns" if MAC else "Downdraft.ico")),
        "--add-data", f"{payload}{SEP}payload", "--add-data", f"{HERE / 'art'}{SEP}art",
        "--add-binary", f"{uv.find_uv_bin()}{SEP}.",
        *(["--onefile"] if WIN else ["--osx-bundle-identifier", "com.lozanovvv.downdraft.setup"])]
for module in ("QtNetwork", "QtQml", "QtQuick", "QtSql", "QtTest", "QtXml", "QtOpenGL"):
    args += ["--exclude-module", f"PySide6.{module}"]
subprocess.run([*args, str(HERE / "installer.py")], check=True)
if MAC:
    stage = OUT / "stage"
    # by lozanovvv_
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    subprocess.run(["ditto", str(OUT / "Downdraft-Setup.app"),
                    str(stage / "Downdraft Setup.app")], check=True)
    subprocess.run(["hdiutil", "create", "-volname", "Downdraft", "-srcfolder", str(stage), "-ov",
                    "-format", "UDZO", str(OUT / "Downdraft-Setup.dmg")], check=True)
