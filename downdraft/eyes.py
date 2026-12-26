"""Зрение: снимок экрана и список кнопок, полей и ссылок активного окна."""
import base64
import io
import queue
import sys
import threading
import time
from dataclasses import dataclass, field, replace

import mss
# by lozanovvv_
from PIL import Image, ImageChops

from . import win
from .config import log

MAC = sys.platform == "darwin"
MAX_SIDE = 1366
MAX_ELEMENTS = 140
SMALL = (480, 270)          # уменьшенный кадр для сравнения
NOTICE = 9 / (480 * 270)     # одно слово видно, мигающий курсор нет
# by lozanovvv_
TYPES = {
    50000: "Button", 50002: "CheckBox", 50003: "ComboBox", 50004: "Edit",
    50005: "Link", 50007: "ListItem", 50011: "MenuItem", 50013: "Radio",
    50015: "Slider", 50016: "Spinner", 50019: "Tab", 50024: "TreeItem",
    50029: "DataItem", 50030: "Document", 50031: "SplitButton",
}


@dataclass
class Element:
    # by lozanovvv_
    id: int
    kind: str
    name: str
    rect: tuple  # left, top, right, bottom в физических пикселях
    password: bool = False
    value: str = ""

    @property
    def center(self):
        left, top, right, bottom = self.rect
        # by lozanovvv_
        return (left + right) // 2, (top + bottom) // 2


@dataclass
class View:
    """Один взгляд на экран. Клод называет координаты снимка, мы переводим их в экранные."""
    image: bytes
    size: tuple
    monitor: tuple
    window: win.Window | None
    # by lozanovvv_
    exe: str
    elements: list = field(default_factory=list)
    titles: list = field(default_factory=list)
    small: Image.Image | None = None

    @property
    def scale(self):
        return self.monitor[2] / self.size[0]

    def to_screen(self, x, y):
        # by lozanovvv_
        left, top, w, h = self.monitor
        px = min(max(round(x * self.scale), 0), w - 1)
        py = min(max(round(y * self.scale), 0), h - 1)
        return left + px, top + py

    def to_image(self, x, y):
        return (round((x - self.monitor[0]) / self.scale),
                round((y - self.monitor[1]) / self.scale))

    def get(self, id_):
        # by lozanovvv_
        for e in self.elements:
            if e.id == id_:
                return e
        raise ValueError(f"элемента {id_} нет в последнем списке")

    def at(self, x, y):
        """Самый маленький элемент под точкой: по нему проверяется опасность клика."""
        hits = [e for e in self.elements
                if e.rect[0] <= x < e.rect[2] and e.rect[1] <= y < e.rect[3]]
        return min(hits, key=lambda e: (e.rect[2] - e.rect[0]) * (e.rect[3] - e.rect[1]),
                   # by lozanovvv_
                   default=None)

    def text(self):
        lines = [f"Image {self.size[0]}x{self.size[1]}. "
                 f"Active window: {self.window.title if self.window else 'none'} [{self.exe}]"]
        if self.titles:
            lines.append("Open windows: " + " | ".join(self.titles[:12]))
        for e in self.elements:
            x, y = self.to_image(*e.center)
            extra = " [password]" if e.password else (f' = "{e.value}"' if e.value else "")
            # by lozanovvv_
            lines.append(f'{e.id} {e.kind} "{e.name}" @{x},{y}{extra}')
        return "\n".join(lines)

    def blocks(self):
        return [{"type": "image", "source": {"type": "base64", "media_type": "image/webp",
                                             "data": base64.b64encode(self.image).decode()}},
                {"type": "text", "text": self.text()}]


class Reader(threading.Thread):
    # by lozanovvv_
    """Читает элементы интерфейса в отдельном потоке: зависшая программа не подвесит агента."""

    def __init__(self):
        super().__init__(daemon=True, name="uia")
        self.jobs = queue.Queue()
        self.busy = False
        self.start()

    def run(self):
        if MAC:
            # by lozanovvv_
            from . import mac_eyes
            self.uia, self._scan = True, mac_eyes.scan
            self._secret = mac_eyes.password_focused
            self._serve()
            return
        try:
            sys.coinit_flags = 0  # многопоточный режим COM, важно до импорта comtypes
            import comtypes.client
            comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen import UIAutomationClient as U
            # by lozanovvv_
            self.uia = comtypes.client.CreateObject(
                "{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=U.IUIAutomation)
            self.cache = self.uia.CreateCacheRequest()
            for prop in (30001, 30003, 30005, 30010, 30019, 30045):
                self.cache.AddProperty(prop)
            cond = None
            for t in TYPES:
                c = self.uia.CreatePropertyCondition(30003, t)
                cond = c if cond is None else self.uia.CreateOrCondition(cond, c)
            visible = self.uia.CreatePropertyCondition(30022, False)
            # by lozanovvv_
            self.cond = self.uia.CreateAndCondition(cond, visible)
        except Exception as e:
            log.warning("UI Automation unavailable, screenshots only: %r", e)
            self.uia = None
        self._serve()

    def _serve(self):
        while True:
            fn, box, done = self.jobs.get()
            self.busy = True
            # by lozanovvv_
            try:
                box.append(fn())
            except Exception as e:
                log.info("uia read failed: %r", e)
            finally:
                self.busy = False
                done.set()

    def call(self, fn, timeout, default):
        if self.busy:
            # by lozanovvv_
            return default
        box, done = [], threading.Event()
        self.jobs.put((fn, box, done))
        done.wait(timeout)
        return box[0] if box else default

    def elements(self, hwnds, timeout=0.9):
        return self.call(lambda: self._scan(hwnds), timeout, [])

    def password_focused(self):
        # by lozanovvv_
        def check():
            if not self.uia:
                return False
            if MAC:
                return self._secret()
            return bool(self.uia.GetFocusedElement().CurrentIsPassword)
        return self.call(check, 0.5, False)

    def _scan(self, hwnds):
        out = []
        # by lozanovvv_
        if not self.uia:
            return out
        for hwnd in hwnds:
            root = self.uia.ElementFromHandle(hwnd)
            arr = root.FindAllBuildCache(4, self.cond, self.cache)
            for i in range(min(arr.Length, 600)):
                e = arr.GetElement(i)
                r = e.CachedBoundingRectangle
                if r.right - r.left < 4 or r.bottom - r.top < 4 or not e.CachedIsEnabled:
                    continue
                # by lozanovvv_
                secret = bool(e.CachedIsPassword)
                value = "" if secret else str(e.GetCachedPropertyValue(30045) or "")
                out.append((TYPES.get(e.CachedControlType, "?"), e.CachedName or "",
                            (r.left, r.top, r.right, r.bottom), secret, value))
        return out


reader = None


# by lozanovvv_
def start():
    global reader
    reader = Reader()


def _clean(s, n):
    s = " ".join(s.split())
    return (s[:n] + "…" if len(s) > n else s).replace('"', "'")


# by lozanovvv_
def grab(monitor):
    left, top, w, h = monitor
    with mss.mss() as cam:
        shot = cam.grab({"left": left, "top": top, "width": w, "height": h})
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


own = {}        # где на экране сам Downdraft: "panel" и "overlay", в пикселях


# by lozanovvv_
def _own_boxes(monitor, size, names):
    left, top, w, h = monitor
    kx, ky = size[0] / w, size[1] / h
    for name in names:
        r = own.get(name)
        if r:
            box = (max(0, int((r[0] - left) * kx) - 1), max(0, int((r[1] - top) * ky) - 1),
                   min(size[0], int((r[2] - left) * kx) + 2),
                   min(size[1], int((r[3] - top) * ky) + 2))
            if box[0] < box[2] and box[1] < box[3]:
                # by lozanovvv_
                yield box


def thumb(img, monitor=None):
    """Маленький кадр для сравнения. Свою анимацию агент за изменения экрана не считает."""
    small = img.resize(SMALL, Image.BILINEAR, reducing_gap=1.5).convert("L")
    if monitor:
        for box in _own_boxes(monitor, SMALL, ("panel", "overlay")):
            small.paste(0, box)
    return small
# by lozanovvv_


def difference(a, b):
    """Доля экрана, которая заметно изменилась: от 0 до 1."""
    if a is None or b is None:
        return 1.0
    hist = ImageChops.difference(a, b).histogram()
    return sum(hist[14:]) / (SMALL[0] * SMALL[1])


# by lozanovvv_
class Watcher(threading.Thread):
    """Непрерывно смотрит на экран. Кадры остаются в памяти ПК и никуда не пишутся."""

    def __init__(self):
        super().__init__(daemon=True, name="watcher")
        self.rate = 0.0             # кадров в секунду, 0 — не смотреть
        self.wake = threading.Event()
        self.frame = self.small = None
        self.monitor = None
        self.hwnd = 0
        # by lozanovvv_
        self.stamp = 0.0            # когда снят последний кадр
        self.changed = 0.0          # когда экран менялся в последний раз
        self.version = 0
        self.frames = 0
        self.start()

    def set_rate(self, rate):
        self.rate = rate
        if rate:
            self.wake.set()
        # by lozanovvv_
        else:
            self.wake.clear()
            self.frame = self.small = None

    @property
    def live(self):
        return self.rate > 0 and time.monotonic() - self.stamp < 0.6

    def run(self):
        cam, fails = None, 0
        # by lozanovvv_
        while True:
            self.wake.wait()
            began = time.monotonic()
            try:
                cam = cam or mss.mss()
                window = win.foreground()
                hwnd = window.hwnd if window else 0
                left, top, w, h = mon = win.monitor_rect(hwnd or None)
                shot = cam.grab({"left": left, "top": top, "width": w, "height": h})
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                # by lozanovvv_
                small = thumb(img, mon)
                if mon != self.monitor or hwnd != self.hwnd \
                        or difference(small, self.small) > NOTICE:
                    self.changed = time.monotonic()
                    self.version += 1
                self.small, self.monitor, self.hwnd = small, mon, hwnd
                if self.rate:
                    self.frame = img
                self.stamp = time.monotonic()
                self.frames += 1
                # by lozanovvv_
                fails = 0
            except Exception as e:      # экран заблокирован или сменилось разрешение
                fails += 1
                if fails == 1:
                    log.info("watcher: %r", e)
                cam = None
                time.sleep(min(2.0, 0.2 * fails))
            rate = self.rate or 1
            time.sleep(max(0.005, 1 / rate - (time.monotonic() - began)))

    # by lozanovvv_
    def still(self, seconds):
        return time.monotonic() - self.changed >= seconds


class Scout(threading.Thread):
    """Как только экран успокоился, заранее готовит взгляд, чтобы Клод не ждал."""

    def __init__(self):
        super().__init__(daemon=True, name="scout")
        self.start()
    # by lozanovvv_

    def run(self):
        while True:
            time.sleep(0.05)
            if watcher.live and watcher.rate > 5 and watcher.still(0.12) \
                    and _ready[0] != watcher.version:
                try:
                    look()
                except Exception as e:
                    log.info("scout: %r", e)
                    # by lozanovvv_
                    time.sleep(0.5)


watcher = None
_ready = (-1, None)         # версия экрана и готовый взгляд на неё
_born = 0.0
_look_lock = threading.Lock()


def forget():
    # by lozanovvv_
    """После действия агента нужен новый взгляд, даже если изменение мелкое."""
    global _born
    _born = 0.0


def watch():
    global watcher
    watcher = Watcher()
    Scout()

# by lozanovvv_

def look():
    """Взгляд на экран: готовый, если с тех пор ничего не изменилось."""
    global _ready, _born
    with _look_lock:
        live = watcher is not None and watcher.live
        version = watcher.version if live else -1
        if live and _ready[0] == version and time.monotonic() - _born < 2:
            return replace(_ready[1], elements=list(_ready[1].elements))
        view = _look(watcher if live else None)
        # by lozanovvv_
        _ready, _born = (version, view), time.monotonic()
        return replace(view, elements=list(view.elements))


def _look(source):
    window = win.foreground()
    monitor = win.monitor_rect(window.hwnd if window else None)
    img = source.frame if source and source.monitor == monitor else None
    if img is None:
        img = grab(monitor)
    # by lozanovvv_
    small = thumb(img, monitor)
    k = min(1.0, MAX_SIDE / max(img.size))
    if k < 1:
        img = img.resize((round(img.width * k), round(img.height * k)), Image.BILINEAR,
                         reducing_gap=2.0)
    for box in _own_boxes(monitor, img.size, ("panel",)):
        if img is (source.frame if source else None):
            img = img.copy()
        img.paste((128, 128, 128), box)     # свою панель модель не видит
    buf = io.BytesIO()
    # by lozanovvv_
    img.save(buf, "WEBP", quality=52, method=0)
    view = View(buf.getvalue(), img.size, monitor, window,
                win.exe_name(window.pid) if window else "")
    view.small = small
    view.titles = [_clean(w.title, 60) for w in win.app_windows()]
    if window:
        # меню и диалоги той же программы живут в соседних окнах
        extra = [w.hwnd for w in win.windows()
                 if w.pid == window.pid and w.hwnd != window.hwnd and w.cls != "Progman"][:3]
        left, top, w, h = monitor
        # by lozanovvv_
        seen = set()
        for kind, name, rect, secret, value in reader.elements([window.hwnd, *extra]):
            cx, cy = (rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2
            name = _clean(name, 70)
            if not (left <= cx < left + w and top <= cy < top + h) or (name, rect) in seen:
                continue
            if not name and kind not in ("Edit", "Slider", "ComboBox", "Document"):
                continue
            seen.add((name, rect))
            view.elements.append(Element(len(view.elements) + 1, kind, name, rect, secret,
                                         # by lozanovvv_
                                         _clean(value, 60) if kind != "Document" else ""))
            if len(view.elements) >= MAX_ELEMENTS:
                break
    return view


def settle(limit=0.5):
    """Ждёт, пока картинка перестанет меняться, но не дольше limit секунд."""
    began = time.monotonic()
    if watcher is not None and watcher.live:
        # by lozanovvv_
        while time.monotonic() - began < limit:
            time.sleep(0.015)
            # нужен кадр, снятый уже после действия
            if watcher.stamp > began + 0.05 and watcher.still(0.1):
                return
        return
    window = win.foreground()
    monitor = win.monitor_rect(window.hwnd if window else None)
    prev = thumb(grab(monitor), monitor)
    while time.monotonic() - began < limit:
        # by lozanovvv_
        time.sleep(0.04)
        cur = thumb(grab(monitor), monitor)
        if difference(prev, cur) < NOTICE:
            return
        prev = cur
