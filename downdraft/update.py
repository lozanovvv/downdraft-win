"""Автообновление с GitHub. Здесь только скачивание, замена файлов идёт в Downdraft.pyw."""
import hashlib
import io
import json
import re
import shutil
import sys
import threading
import time
import urllib.request
# by lozanovvv_
import zipfile
from pathlib import Path

from . import __version__
from .config import log

REPO = "lozanovvv/downdraft-" + ("mac" if sys.platform == "darwin" else "win")
API = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "Downdraft-update.zip"
ROOT = Path(__file__).resolve().parent.parent
# by lozanovvv_
STAGE = ROOT / "update"
EVERY = 6 * 3600
LIMIT = 60 * 1024 * 1024


def number(text):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(map(int, m.groups())) if m else None


# by lozanovvv_
def newer(tag):
    return bool(number(tag)) and number(tag) > number(__version__)


def _get(url):
    ask = urllib.request.Request(url, headers={"User-Agent": f"Downdraft/{__version__}"})
    with urllib.request.urlopen(ask, timeout=30) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise RuntimeError("обновление слишком большое")
    # by lozanovvv_
    return data


def check(root=STAGE, get=_get):
    """Скачивает новую версию в папку update. Возвращает её номер или пустую строку."""
    release = json.loads(get(API))
    tag = release.get("tag_name", "")
    if not newer(tag):
        return ""
    version = ".".join(map(str, number(tag)))
    # by lozanovvv_
    ready = root / "ready"
    if ready.exists() and ready.read_text() == version:
        return version              # уже скачано, ждёт перезапуска
    asset = next((a for a in release.get("assets", []) if a["name"] == ASSET), None)
    if not asset or not asset["browser_download_url"].startswith(
            f"https://github.com/{REPO}/releases/download/"):
        return ""
    kind, _, want = (asset.get("digest") or "").partition(":")
    data = get(asset["browser_download_url"])
    if kind != "sha256" or hashlib.sha256(data).hexdigest() != want:
        # by lozanovvv_
        raise RuntimeError("контрольная сумма обновления не совпала")
    shutil.rmtree(root, ignore_errors=True)
    new = root / "new"
    new.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():   # ни один файл не должен выйти за пределы папки
            if not (new / name).resolve().is_relative_to(new.resolve()):
                raise RuntimeError("в обновлении неверный путь")
        z.extractall(new)
    inside = (new / "downdraft/__init__.py").read_text(encoding="utf-8")
    # by lozanovvv_
    if f'__version__ = "{version}"' not in inside:
        raise RuntimeError("в обновлении другая версия")
    ready.write_text(version)
    return version


class Updater(threading.Thread):
    """Проверяет обновления в фоне. on_ready(версия) вызывается, когда всё скачано."""

    def __init__(self, cfg, on_ready):
        # by lozanovvv_
        super().__init__(daemon=True, name="update")
        self.cfg, self.on_ready = cfg, on_ready
        self.now = threading.Event()

    def run(self):
        time.sleep(20)              # не мешаем запуску
        while True:
            if self.cfg["updates"] and not (ROOT / ".git").exists():
                try:
                    version = check()
                    # by lozanovvv_
                    if version:
                        log.info("update %s is ready", version)
                        self.on_ready(version)
                except Exception as e:
                    log.info("update check: %r", e)
            self.now.wait(EVERY)
            self.now.clear()
