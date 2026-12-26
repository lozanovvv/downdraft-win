"""Прямая работа с macOS. Те же функции, что в win.py, поэтому остальной код общий."""
import fcntl
import os
import plistlib
import re
import subprocess
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
# by lozanovvv_
from pathlib import Path

import objc
import Quartz as Q
from AppKit import (NSApplication, NSEvent, NSPasteboard, NSPasteboardTypeString,
                    NSRunningApplication, NSWorkspace)
from ApplicationServices import (AXIsProcessTrusted, AXIsProcessTrustedWithOptions,
                                 AXUIElementCopyAttributeValue, AXUIElementCreateApplication,
                                 AXUIElementPerformAction, AXUIElementSetAttributeValue)

# by lozanovvv_
MAGIC = 0x444F574E          # метка наших событий: наблюдатель отличает агента от человека
CMD = "cmd"
DEAF = "macOS не пропускает нажатия. Дайте Downdraft доступ: System Settings, " \
       "Privacy & Security, Accessibility"
SOURCE = Q.CGEventSourceCreate(Q.kCGEventSourceStateHIDSystemState)

CTRL, SHIFT, ALT, WIN = 59, 56, 58, 55
_LETTERS = dict(zip("asdfhgzxcvbqweryt123465=97-80]ou[ip", (
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26,
    27, 28, 29, 30, 31, 32, 33, 34, 35)))
# by lozanovvv_
VK = {
    **_LETTERS, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44,
    "n": 45, "m": 46, ".": 47, "`": 50, "~": 50, "tilde": 50, "grave": 50, "slash": 44,
    "comma": 43, "period": 47, "minus": 27, "plus": 24,
    "enter": 36, "return": 36, "tab": 48, "space": 49, "backspace": 51, "esc": 53, "escape": 53,
    "cmd": WIN, "command": WIN, "win": WIN, "windows": WIN, "shift": SHIFT, "capslock": 57,
    "alt": ALT, "option": ALT, "ctrl": CTRL, "control": CTRL, "fn": 63,
    "delete": 117, "del": 117, "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
    "left": 123, "right": 124, "down": 125, "up": 126, "insert": 114,
    "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100,
    # by lozanovvv_
    "f9": 101, "f10": 109, "f11": 103, "f12": 111, "f13": 105, "f14": 107, "f15": 113,
    "num0": 82, "num1": 83, "num2": 84, "num3": 85, "num4": 86, "num5": 87, "num6": 88,
    "num7": 89, "num8": 91, "num9": 92, "num+": 69, "num-": 78, "num*": 67, "num/": 75,
    "volumeup": 1000, "volumedown": 1001, "volumemute": 1007,
    "mediaplay": 1016, "medianext": 1017, "mediaprev": 1018,
}
MODIFIERS = {CTRL: Q.kCGEventFlagMaskControl, SHIFT: Q.kCGEventFlagMaskShift,
             ALT: Q.kCGEventFlagMaskAlternate, WIN: Q.kCGEventFlagMaskCommand}


# by lozanovvv_
def dpi_aware():
    """На Mac координаты всегда в точках, готовить ничего не нужно."""


# ---------- мышь ----------

def _post(event):
    if event is None:
        raise RuntimeError(DEAF)
    Q.CGEventSetIntegerValueField(event, Q.kCGEventSourceUserData, MAGIC)
    # by lozanovvv_
    Q.CGEventPost(Q.kCGHIDEventTap, event)


def cursor():
    p = Q.CGEventGetLocation(Q.CGEventCreate(None))
    return int(p.x), int(p.y)


BUTTONS = {
    "left": (Q.kCGEventLeftMouseDown, Q.kCGEventLeftMouseUp, Q.kCGEventLeftMouseDragged, 0),
    # by lozanovvv_
    "right": (Q.kCGEventRightMouseDown, Q.kCGEventRightMouseUp, Q.kCGEventRightMouseDragged, 1),
    "middle": (Q.kCGEventOtherMouseDown, Q.kCGEventOtherMouseUp, Q.kCGEventOtherMouseDragged, 2)}
_down = set()
_last = [0.0, (0, 0), 0]        # время, место и номер щелчка подряд


def move(x, y):
    kind, number = Q.kCGEventMouseMoved, 0
    for name in _down:
        kind, number = BUTTONS[name][2], BUTTONS[name][3]
    # by lozanovvv_
    _post(Q.CGEventCreateMouseEvent(SOURCE, kind, (x, y), number))


def button(name, down):
    at = cursor()
    if down:
        near = abs(at[0] - _last[1][0]) < 4 and abs(at[1] - _last[1][1]) < 4
        _last[2] = _last[2] + 1 if near and time.monotonic() - _last[0] < 0.4 else 1
        _last[0], _last[1] = time.monotonic(), at
        _down.add(name)
    # by lozanovvv_
    else:
        _down.discard(name)
    e = Q.CGEventCreateMouseEvent(SOURCE, BUTTONS[name][0 if down else 1], at, BUTTONS[name][3])
    if e is not None:               # иначе два щелчка не станут двойным
        Q.CGEventSetIntegerValueField(e, Q.kCGMouseEventClickState, _last[2])
    _post(e)


def wheel(clicks, horizontal=False):
    n = int(clicks * 4)
    # by lozanovvv_
    _post(Q.CGEventCreateScrollWheelEvent(SOURCE, Q.kCGScrollEventUnitLine, 2,
                                          0 if horizontal else n, n if horizontal else 0))


# ---------- клавиатура ----------

def parse_keys(combo):
    out = []
    combo = combo.strip().lower().replace("++", "+plus")
    for part in (p.strip() for p in combo.split("+")):
        # by lozanovvv_
        if part not in VK:
            raise ValueError(f"неизвестная клавиша: {part}")
        out.append(VK[part])
    return out


def _media(code, down):
    """Громкость и плеер: особые события, обычных кодов у них нет."""
    state = 0xA if down else 0xB
    e = NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(  # noqa: E501
        # by lozanovvv_
        14, (0, 0), state << 8, 0, 0, None, 8, (code << 16) | (state << 8), -1)
    _post(e.CGEvent())


def _strokes(keys, down):
    flags = 0
    for k in keys:
        if down or k not in MODIFIERS:
            flags |= MODIFIERS.get(k, 0)
    for k in keys if down else reversed(keys):
        # by lozanovvv_
        if k >= 1000:
            _media(k - 1000, down)
            continue
        e = Q.CGEventCreateKeyboardEvent(SOURCE, k, down)
        if e is not None:
            Q.CGEventSetFlags(e, flags if down or k not in MODIFIERS else 0)
        _post(e)


@contextmanager
# by lozanovvv_
def held(combo):
    keys = parse_keys(combo)
    try:
        _strokes(keys, True)
        yield
    finally:
        _strokes(keys, False)


def press(combo):
    # by lozanovvv_
    with held(combo):
        time.sleep(0.045)


def guarded():
    """Без разрешения Accessibility система молча отбрасывает ввод."""
    return not AXIsProcessTrusted()


def release_all():
    # by lozanovvv_
    try:
        for name in list(_down):
            button(name, False)
        now = Q.CGEventSourceFlagsState(Q.kCGEventSourceStateHIDSystemState)
        for k, flag in MODIFIERS.items():
            if now & flag:
                e = Q.CGEventCreateKeyboardEvent(SOURCE, k, False)
                Q.CGEventSetFlags(e, 0)
                _post(e)
    except RuntimeError:
        # by lozanovvv_
        pass


def type_char(ch):
    for down in (True, False):
        e = Q.CGEventCreateKeyboardEvent(SOURCE, 0, down)
        if e is not None:
            Q.CGEventSetFlags(e, 0)
            Q.CGEventKeyboardSetUnicodeString(e, len(ch.encode("utf-16-le")) // 2, ch)
        _post(e)
# by lozanovvv_


# ---------- буфер обмена ----------

def clipboard_text():
    """Текст, "" если пусто и None, если там картинка или файлы."""
    board = NSPasteboard.generalPasteboard()
    kinds = list(board.types() or [])
    if not kinds:
        return ""
    # by lozanovvv_
    if any("image" in k or "tiff" in k or "png" in k or "file-url" in k for k in kinds):
        return None
    text = board.stringForType_(NSPasteboardTypeString)
    return None if text is None else str(text)


def set_clipboard(text):
    board = NSPasteboard.generalPasteboard()
    board.clearContents()
    if text:
        # by lozanovvv_
        board.setString_forType_(text, NSPasteboardTypeString)
        # менеджеры буфера не запоминают служебную вставку
        board.setString_forType_("", "org.nspasteboard.TransientType")


# ---------- окна ----------

@dataclass
class Window:
    hwnd: int
    # by lozanovvv_
    title: str
    cls: str
    pid: int
    rect: tuple = (0, 0, 0, 0)


def _listed(option=Q.kCGWindowListOptionOnScreenOnly | Q.kCGWindowListExcludeDesktopElements):
    with objc.autorelease_pool():
        return [dict(w) for w in Q.CGWindowListCopyWindowInfo(option, 0) or []]

# by lozanovvv_

def windows():
    """Окна программ сверху вниз, без окон самого Downdraft."""
    out = []
    for w in _listed():
        pid = int(w.get("kCGWindowOwnerPID", 0))
        b = w.get("kCGWindowBounds") or {}
        if w.get("kCGWindowLayer") or pid == os.getpid() or b.get("Width", 0) < 40 \
                or b.get("Height", 0) < 30:
            continue
        # by lozanovvv_
        owner = str(w.get("kCGWindowOwnerName") or "")
        title = str(w.get("kCGWindowName") or "")
        x, y = int(b["X"]), int(b["Y"])
        out.append(Window(int(w["kCGWindowNumber"]), f"{title} - {owner}" if title else owner,
                          owner, pid, (x, y, x + int(b["Width"]), y + int(b["Height"]))))
    return out


def app_windows():
    return windows()
# by lozanovvv_


def _front_pid():
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return app.processIdentifier() if app else 0


def foreground():
    found, pid = windows(), _front_pid()
    return next((w for w in found if w.pid == pid), found[0] if found else None)
# by lozanovvv_


def attribute(element, name):
    error, value = AXUIElementCopyAttributeValue(element, name, None)
    return None if error else value


def focus(hwnd):
    w = next((w for w in windows() if w.hwnd == hwnd), None)
    if not w:
        # by lozanovvv_
        return False
    app = NSRunningApplication.runningApplicationWithProcessIdentifier_(w.pid)
    element = AXUIElementCreateApplication(w.pid)
    for one in attribute(element, "AXWindows") or []:
        title = attribute(one, "AXTitle")
        if title and w.title.startswith(str(title)):
            AXUIElementPerformAction(one, "AXRaise")
            break
    for _ in range(4):
        if app:
            # by lozanovvv_
            app.activateWithOptions_(2)
        AXUIElementSetAttributeValue(element, "AXFrontmost", True)
        time.sleep(0.1)
        top = foreground()
        if top and top.pid == w.pid:
            return True
    return False


def yield_focus():
    # by lozanovvv_
    if _front_pid() == os.getpid():
        w = foreground()
        if w:
            focus(w.hwnd)


def exe_name(pid):
    app = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    url = app.bundleURL() if app else None
    if url:
        # by lozanovvv_
        return Path(str(url.path())).stem.lower()
    return str(app.localizedName()).lower() if app and app.localizedName() else ""


def monitor_rect(hwnd=None):
    """Границы экрана в точках: (left, top, width, height)."""
    x, y = cursor()
    if hwnd:
        w = next((w for w in windows() if w.hwnd == hwnd), None)
        if w:
            # by lozanovvv_
            x, y = (w.rect[0] + w.rect[2]) // 2, (w.rect[1] + w.rect[3]) // 2
    _, ids, count = Q.CGGetDisplaysWithPoint((x, y), 1, None, None)
    b = Q.CGDisplayBounds(ids[0] if count else Q.CGMainDisplayID())
    return int(b.origin.x), int(b.origin.y), int(b.size.width), int(b.size.height)


def is_own(x, y):
    """Плашка или окно самого Downdraft: их нажимает только человек."""
    from . import eyes
    r = eyes.own.get("panel")
    # by lozanovvv_
    if r and r[0] <= x <= r[2] and r[1] <= y <= r[3]:
        return True
    for w in _listed():
        b = w.get("kCGWindowBounds") or {}
        if not (b.get("X", 0) <= x < b.get("X", 0) + b.get("Width", 0)
                and b.get("Y", 0) <= y < b.get("Y", 0) + b.get("Height", 0)):
            continue
        if w.get("kCGWindowOwnerPID") != os.getpid():
            if w.get("kCGWindowLayer", 0) == 0:
                return False
            # by lozanovvv_
            continue
        if not str(w.get("kCGWindowName") or "").startswith("Downdraft") \
                or w.get("kCGWindowLayer", 0) == 0:
            return True             # меню, предупреждение или окно ключа
    return False


def find_window(title):
    q = title.strip().lower()
    return next((w for w in windows() if q and q in w.title.lower()), None)
# by lozanovvv_


def capture(hwnd):
    """(ширина, высота, BGRX) или None, если окна нет."""
    with objc.autorelease_pool():
        img = Q.CGWindowListCreateImage(Q.CGRectNull, Q.kCGWindowListOptionIncludingWindow, hwnd,
                                        Q.kCGWindowImageBoundsIgnoreFraming
                                        | Q.kCGWindowImageNominalResolution)
        if img is None:
            return None
        # by lozanovvv_
        w, h = Q.CGImageGetWidth(img), Q.CGImageGetHeight(img)
        if w < 20 or h < 20:
            return None
        row = Q.CGImageGetBytesPerRow(img)
        raw = bytes(Q.CGDataProviderCopyData(Q.CGImageGetDataProvider(img)))
    if row != w * 4:
        raw = b"".join(raw[i * row:i * row + w * 4] for i in range(h))
    return w, h, raw


# by lozanovvv_
# ---------- окна самого Downdraft ----------

def _ns_window(win_id):
    view = objc.objc_object(c_void_p=int(win_id))
    return view.window()


def show_in_capture(win_id, visible):
    w = _ns_window(win_id)
    if w is not None:
        # by lozanovvv_
        w.setSharingType_(1 if visible else 0)


def float_window(win_id):
    """Поверх полноэкранных программ и на всех рабочих столах, без захвата фокуса."""
    w = _ns_window(win_id)
    if w is not None:
        w.setStyleMask_(w.styleMask() | 128)
        w.setLevel_(25)
        w.setCollectionBehavior_(1 | 16 | 256)
        # by lozanovvv_
        w.setHidesOnDeactivate_(False)


def let_through(win_id, on):
    """Прозрачные места плашки не должны ловить щелчки."""
    w = _ns_window(win_id)
    if w is not None and bool(w.ignoresMouseEvents()) != on:
        w.setIgnoresMouseEvents_(on)


# by lozanovvv_
def no_dock_icon():
    NSApplication.sharedApplication().setActivationPolicy_(1)


# ---------- разрешения, запуск ----------

def permissions():
    """Просит недостающие разрешения. Возвращает названия тех, которых ещё нет."""
    missing = []
    if not AXIsProcessTrustedWithOptions({"AXTrustedCheckOptionPrompt": True}):
        # by lozanovvv_
        missing.append("Accessibility")
    if not Q.CGPreflightScreenCaptureAccess():
        Q.CGRequestScreenCaptureAccess()
        missing.append("Screen Recording")
    return missing


def alone():
    """Замок одного экземпляра или None, если программа уже запущена."""
    from .config import BASE
    # by lozanovvv_
    BASE.mkdir(parents=True, exist_ok=True)
    f = open(BASE / "lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return f


def alert(text):
    # by lozanovvv_
    subprocess.run(["osascript", "-e", 'on run a\ndisplay alert "Downdraft" message (item 1 of a)'
                    '\nend run', text], check=False)


def open_file(path):
    subprocess.Popen(["open", str(path)])


AGENT = Path.home() / "Library/LaunchAgents/com.lozanovvv.downdraft.plist"
BUNDLE = Path.home() / "Applications/Downdraft.app"
# by lozanovvv_


def set_autostart(on):
    if on and BUNDLE.exists():
        AGENT.parent.mkdir(parents=True, exist_ok=True)
        AGENT.write_bytes(plistlib.dumps({
            "Label": "com.lozanovvv.downdraft", "RunAtLoad": True,
            "ProgramArguments": ["/usr/bin/open", "-a", str(BUNDLE), "--args", "--hidden"]}))
    elif not on:
        AGENT.unlink(missing_ok=True)
# by lozanovvv_


# ---------- программы ----------

ALIASES = {
    "дискорд": "discord", "хром": "google chrome", "гугл хром": "google chrome",
    "chrome": "google chrome", "сафари": "safari", "телеграм": "telegram",
    "телеграмм": "telegram", "телега": "telegram", "стим": "steam", "спотифай": "spotify",
    "проводник": "finder", "файндер": "finder", "блокнот": "textedit", "заметки": "notes",
    "калькулятор": "calculator", "настройки": "system settings", "параметры": "system settings",
    # by lozanovvv_
    "терминал": "terminal", "почта": "mail", "почту": "mail", "календарь": "calendar",
    "музыка": "music", "музыку": "music", "сообщения": "messages", "фото": "photos",
    "карты": "maps", "ворд": "microsoft word", "эксель": "microsoft excel",
    "обс": "obs", "фаерфокс": "firefox", "вс код": "visual studio code", "клод": "claude",
    "фотошоп": "adobe photoshop", "мониторинг системы": "activity monitor",
    "диспетчер задач": "activity monitor",
}
PLACES = ("/Applications", str(Path.home() / "Applications"), "/System/Applications",
          "/System/Applications/Utilities", "/System/Library/CoreServices/Applications")
_apps = {}
# by lozanovvv_
_apps_ready = threading.Event()


def load_apps():
    found = {"finder": ("Finder", "/System/Library/CoreServices/Finder.app")}
    try:
        for place in map(Path, PLACES):
            for p in [*place.glob("*.app"), *place.glob("*/*.app")]:
                found.setdefault(p.stem.lower(), (p.stem, str(p)))
        safari = Path("/System/Cryptexes/App/System/Applications/Safari.app")
        # by lozanovvv_
        if safari.exists():
            found.setdefault("safari", ("Safari", str(safari)))
        _apps.update(found)
    except OSError:
        _apps.update(found)
    finally:
        _apps_ready.set()


def find_app(name):
    # by lozanovvv_
    _apps_ready.wait(5)
    q = re.sub(r"[«»\"'.!?]", "", name).strip().lower()
    if not q:
        return None
    for n in dict.fromkeys((ALIASES.get(q, q), q)):
        if n in _apps:
            return _apps[n]
    for n in dict.fromkeys((ALIASES.get(q, q), q)):
        hits = [k for k in _apps if re.search(rf"(^|\W){re.escape(n)}", k)
                and "uninstall" not in k]
        # by lozanovvv_
        if hits:
            return _apps[min(hits, key=len)]
    return None


def open_target(name):
    """Открывает программу или веб-адрес. Произвольные файлы не запускает."""
    name = name.strip()
    if re.match(r"https?://\S+$", name, re.I):
        open_file(name)
        # by lozanovvv_
        return name
    if re.match(r"(www\.)?[\w-]+(\.[\w-]+)*\.(com|ru|org|net|io|ai|gg|tv|me|dev|app)(/\S*)?$",
                name, re.I):
        open_file("https://" + name)
        return name
    app = find_app(name)
    if not app:
        raise ValueError(f"программа «{name}» не найдена")
    subprocess.Popen(["open", "-a", app[1]])
    return app[0]
