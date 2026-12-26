"""Прямая работа с Windows: мышь, клавиатура, окна, запуск программ."""
import ctypes
import json
import os
import re
import subprocess
import threading
import time
from contextlib import contextmanager
from ctypes import wintypes as wt
# by lozanovvv_
from dataclasses import dataclass

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

MAGIC = 0x444F574E  # метка наших событий: хуки отличают агента от человека
NO_WINDOW = 0x08000000
CMD = "ctrl"
DEAF = "окно, вероятно, запущено от администратора, и Windows не пропускает туда нажатия"
# by lozanovvv_
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                # by lozanovvv_
                ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]
# by lozanovvv_


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT),
                ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wt.UINT
user32.GetForegroundWindow.restype = wt.HWND
# by lozanovvv_
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
user32.MonitorFromPoint.restype = ctypes.c_void_p
user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsIconic.argtypes = [wt.HWND]
# by lozanovvv_
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SwitchToThisWindow.argtypes = [wt.HWND, wt.BOOL]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.SetWindowDisplayAffinity.argtypes = [wt.HWND, wt.DWORD]
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT
advapi32.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
# by lozanovvv_
user32.VkKeyScanW.argtypes = [wt.WCHAR]
user32.VkKeyScanW.restype = ctypes.c_short
user32.RegisterHotKey.argtypes = [wt.HWND, ctypes.c_int, wt.UINT, wt.UINT]
user32.OpenClipboard.argtypes = [wt.HWND]
user32.GetClipboardData.argtypes = [wt.UINT]
user32.GetClipboardData.restype = ctypes.c_void_p
user32.SetClipboardData.argtypes = [wt.UINT, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p
user32.EnumClipboardFormats.argtypes = [wt.UINT]
kernel32.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
# by lozanovvv_
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.QueryFullProcessImageNameW.argtypes = [
    # by lozanovvv_
    wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.GetCurrentThreadId.restype = wt.DWORD

VK = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "windows": 0x5B, "enter": 0x0D, "return": 0x0D, "esc": 0x1B, "escape": 0x1B,
    "tab": 0x09, "space": 0x20, "backspace": 0x08, "delete": 0x2E, "del": 0x2E,
    "insert": 0x2D, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "capslock": 0x14,
    "printscreen": 0x2C, "menu": 0x5D, "volumemute": 0xAD, "volumedown": 0xAE,
    # by lozanovvv_
    "volumeup": 0xAF, "medianext": 0xB0, "mediaprev": 0xB1, "mediaplay": 0xB3,
    "plus": 0xBB, "minus": 0xBD, "comma": 0xBC, "period": 0xBE,
    "pause": 0x13, "numlock": 0x90, "scrolllock": 0x91,
    # знаки по месту на клавиатуре: в русской раскладке клавиша та же
    "`": 0xC0, "~": 0xC0, "tilde": 0xC0, "grave": 0xC0, "/": 0xBF, "slash": 0xBF,
    ";": 0xBA, "'": 0xDE, "[": 0xDB, "]": 0xDD, "\\": 0xDC, ",": 0xBC, ".": 0xBE,
    "-": 0xBD, "=": 0xBB,
    "num+": 0x6B, "num-": 0x6D, "num*": 0x6A, "num/": 0x6F,
    **{f"num{i}": 0x60 + i for i in range(10)},
    **{f"f{i}": 0x6F + i for i in range(1, 25)},
# by lozanovvv_
}
EXTENDED = {0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x26, 0x28, 0x25, 0x27, 0x5B, 0x5D,
            0x2C, 0x6F, 0x90, 0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB3}
MODIFIERS = {0x11: 2, 0x10: 4, 0x12: 1, 0x5B: 8}


def dpi_aware():
    """Работаем в настоящих пикселях, иначе на 4K клики уйдут мимо."""
    try:
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        # by lozanovvv_
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError, OSError):
        user32.SetProcessDPIAware()


def _send(*items):
    arr = (INPUT * len(items))(*items)
    if user32.SendInput(len(items), arr, ctypes.sizeof(INPUT)) != len(items):
        raise RuntimeError("Windows отклонила ввод: окно открыто с правами администратора "
                           "или экран заблокирован")
# by lozanovvv_


def _mouse(flags, data=0, dx=0, dy=0):
    i = INPUT(type=0)
    i.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, MAGIC)
    return i


def _key(vk=0, scan=0, flags=0):
    i = INPUT(type=1)
    # by lozanovvv_
    i.ki = KEYBDINPUT(vk, scan, flags, 0, MAGIC)
    return i


def cursor():
    p = wt.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


# by lozanovvv_
def move(x, y):
    left, top = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)
    w, h = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)
    ax = int(((x - left) * 65536 + 32768) / max(1, w))
    ay = int(((y - top) * 65536 + 32768) / max(1, h))
    _send(_mouse(0x0001 | 0x8000 | 0x4000, 0, ax, ay))


BUTTONS = {"left": (2, 4), "right": (8, 16), "middle": (32, 64)}

# by lozanovvv_

def button(name, down):
    _send(_mouse(BUTTONS[name][0 if down else 1]))


def wheel(clicks, horizontal=False):
    _send(_mouse(0x1000 if horizontal else 0x0800, int(clicks * 120)))


def parse_keys(combo):
    # by lozanovvv_
    out = []
    combo = combo.strip().lower().replace("++", "+plus")
    for part in (p.strip() for p in combo.split("+")):
        if part in VK:
            out.append(VK[part])
        elif len(part) == 1 and part.isascii() and part.isalnum():
            out.append(ord(part.upper()))
        elif len(part) == 1:
            code = user32.VkKeyScanW(part)
            if code == -1:
                # by lozanovvv_
                raise ValueError(f"неизвестная клавиша: {part}")
            out.append(code & 0xFF)
        else:
            raise ValueError(f"неизвестная клавиша: {part}")
    return out


def _stroke(vk, up):
    """Событие с аппаратным кодом клавиши: игры смотрят на него, а не на букву."""
    scan = 0x37 if vk == 0x2C else user32.MapVirtualKeyW(vk, 0)
    # by lozanovvv_
    return _key(vk, scan, (2 if up else 0) | (1 if vk in EXTENDED else 0))


@contextmanager
def held(combo):
    """Клавиши зажаты, пока выполняется тело, и отпускаются при любом исходе."""
    keys = parse_keys(combo)
    try:
        _send(*[_stroke(k, False) for k in keys])
        yield
    # by lozanovvv_
    finally:
        _send(*[_stroke(k, True) for k in reversed(keys)])


def press(combo):
    with held(combo):
        time.sleep(0.045)       # дольше кадра игры, иначе она нажатия не заметит


def guarded():
    # by lozanovvv_
    """Активное окно, похоже, запущено от администратора: Windows молча отбросит ввод."""
    w = foreground()
    if not w or ctypes.windll.shell32.IsUserAnAdmin():
        return False
    h = kernel32.OpenProcess(0x1000, False, w.pid)
    if not h:
        return True
    try:
        token = wt.HANDLE()
        if advapi32.OpenProcessToken(h, 8, ctypes.byref(token)):
            # by lozanovvv_
            kernel32.CloseHandle(token)
            return False
        return ctypes.get_last_error() == 5
    finally:
        kernel32.CloseHandle(h)


def release_all():
    """После остановки ни кнопка мыши, ни Ctrl не должны остаться зажатыми."""
    try:
        # by lozanovvv_
        for name, vk in (("left", 1), ("right", 2)):
            if user32.GetAsyncKeyState(vk) & 0x8000:
                button(name, False)
        stuck = [vk for vk in MODIFIERS if user32.GetAsyncKeyState(vk) & 0x8000]
        if stuck:
            _send(*[_stroke(vk, True) for vk in stuck])
    except RuntimeError:
        pass


# by lozanovvv_
def type_char(ch):
    raw = ch.encode("utf-16-le")
    units = [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]
    _send(*[_key(0, u, 4) for u in units], *[_key(0, u, 4 | 2) for u in units])


# ---------- буфер обмена ----------

CF_TEXT = 13

# by lozanovvv_

def _clipboard():
    for _ in range(20):
        if user32.OpenClipboard(None):
            return
        time.sleep(0.02)
    raise RuntimeError("буфер обмена занят другой программой")


def clipboard_text():
    # by lozanovvv_
    """Текст из буфера, "" если он пуст и None, если там картинка или файлы."""
    _clipboard()
    try:
        formats, f = set(), user32.EnumClipboardFormats(0)
        while f:
            formats.add(f)
            f = user32.EnumClipboardFormats(f)
        if not formats:
            return ""
        if CF_TEXT not in formats or formats & {2, 8, 15, 17}:
            # by lozanovvv_
            return None
        h = user32.GetClipboardData(CF_TEXT)
        ptr = kernel32.GlobalLock(h) if h else None
        if not ptr:
            return None
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(h)
    finally:
        # by lozanovvv_
        user32.CloseClipboard()


def set_clipboard(text):
    def put(fmt, raw):
        h = kernel32.GlobalAlloc(2, len(raw))
        ptr = kernel32.GlobalLock(h)
        ctypes.memmove(ptr, raw, len(raw))
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(fmt, h)
    # by lozanovvv_
    _clipboard()
    try:
        user32.EmptyClipboard()
        if text:
            put(CF_TEXT, text.encode("utf-16-le") + b"\0\0")
            # просим журнал буфера (Win+V) не запоминать служебную вставку
            put(user32.RegisterClipboardFormatW(
                "ExcludeClipboardContentFromMonitorProcessing"), b"\0\0\0\0")
    finally:
        user32.CloseClipboard()
# by lozanovvv_


# ---------- окна ----------

@dataclass
class Window:
    hwnd: int
    title: str
    cls: str
    pid: int
# by lozanovvv_


def _describe(hwnd):
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    title = buf.value
    user32.GetClassNameW(hwnd, buf, 512)
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return Window(hwnd, title, buf.value, pid.value)
# by lozanovvv_


def windows():
    """Видимые окна сверху вниз, без окон самого Downdraft."""
    found = []

    def visit(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            w = _describe(hwnd)
            if w.pid != os.getpid():
                # by lozanovvv_
                found.append(w)
        return True
    user32.EnumWindows(WNDENUMPROC(visit), 0)
    return found


SHELL = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def app_windows():
    # by lozanovvv_
    return [w for w in windows() if w.title and w.cls not in SHELL
            and w.cls != "Windows.UI.Core.CoreWindow" and not user32.GetWindow(w.hwnd, 4)]


def foreground():
    """Окно, с которым работает человек. Своё окно пропускаем."""
    hwnd = user32.GetForegroundWindow()
    if hwnd:
        w = _describe(hwnd)
        if w.pid != os.getpid():
            # by lozanovvv_
            return w
    return next((w for w in app_windows() if not user32.IsIconic(w.hwnd)), None)


def focus(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    for attempt in range(4):
        if user32.GetForegroundWindow() == hwnd:
            return True
        # by lozanovvv_
        if attempt == 1:
            # Windows разрешает смену окна процессу, от которого пришёл последний ввод
            _send(_key(0xE8), _key(0xE8, 0, 2))
        if attempt == 2:
            user32.SwitchToThisWindow(hwnd, True)
        else:
            user32.SetForegroundWindow(hwnd)
        time.sleep(0.08)
    return user32.GetForegroundWindow() == hwnd

# by lozanovvv_

def yield_focus():
    """Если активна наша панель, вернуть фокус окну человека."""
    hwnd = user32.GetForegroundWindow()
    if hwnd and _describe(hwnd).pid == os.getpid():
        w = foreground()
        if w:
            focus(w.hwnd)


# by lozanovvv_
def exe_name(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return ""
    try:
        size = wt.DWORD(1024)
        buf = ctypes.create_unicode_buffer(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ""
    # by lozanovvv_
    finally:
        kernel32.CloseHandle(h)


def monitor_rect(hwnd=None):
    """Физические границы монитора: (left, top, width, height)."""
    if hwnd:
        mon = user32.MonitorFromWindow(hwnd, 2)
    else:
        mon = user32.MonitorFromPoint(wt.POINT(*cursor()), 2)
    # by lozanovvv_
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(info)
    user32.GetMonitorInfoW(mon, ctypes.byref(info))
    r = info.rcMonitor
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def show_in_capture(hwnd, visible):
    """Видно ли окно на демонстрации и записи экрана."""
    user32.SetWindowDisplayAffinity(int(hwnd), 0 if visible else 0x11)
# by lozanovvv_


user32.WindowFromPoint.argtypes = [wt.POINT]
user32.WindowFromPoint.restype = wt.HWND


def is_own(x, y):
    """Под точкой окно самого Downdraft: агенту сюда нельзя, здесь отвечает человек."""
    hwnd = user32.WindowFromPoint(wt.POINT(int(x), int(y)))
    return bool(hwnd) and _describe(hwnd).pid == os.getpid()
# by lozanovvv_


# ---------- снимок окна, закрытого другими ----------

gdi32 = ctypes.WinDLL("gdi32")
for _f, _args, _res in (
        (user32.GetDC, [wt.HWND], wt.HDC), (user32.ReleaseDC, [wt.HWND, wt.HDC], ctypes.c_int),
        (user32.PrintWindow, [wt.HWND, wt.HDC, wt.UINT], wt.BOOL),
        (gdi32.CreateCompatibleDC, [wt.HDC], wt.HDC), (gdi32.DeleteDC, [wt.HDC], wt.BOOL),
        (gdi32.CreateCompatibleBitmap, [wt.HDC, ctypes.c_int, ctypes.c_int], wt.HBITMAP),
        # by lozanovvv_
        (gdi32.SelectObject, [wt.HDC, wt.HGDIOBJ], wt.HGDIOBJ),
        (gdi32.DeleteObject, [wt.HGDIOBJ], wt.BOOL),
        (gdi32.GetDIBits, [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p,
                           ctypes.c_void_p, wt.UINT], ctypes.c_int)):
    _f.argtypes, _f.restype = _args, _res


def find_window(title):
    q = title.strip().lower()
    return next((w for w in app_windows() if q and q in w.title.lower()), None)
# by lozanovvv_


def capture(hwnd):
    """(ширина, высота, BGRX) или None, если окно свёрнуто или закрыто."""
    r = wt.RECT()
    if user32.IsIconic(hwnd) or not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    w, h = r.right - r.left, r.bottom - r.top
    if w < 20 or h < 20:
        return None
    # by lozanovvv_
    screen = user32.GetDC(None)
    dc = gdi32.CreateCompatibleDC(screen)
    bmp = gdi32.CreateCompatibleBitmap(screen, w, h)
    old = gdi32.SelectObject(dc, bmp)
    try:
        ok = user32.PrintWindow(hwnd, dc, 2)
        gdi32.SelectObject(dc, old)
        head = (ctypes.c_uint32 * 11)(40, w, -h & 0xFFFFFFFF, 1 | 32 << 16)
        buf = ctypes.create_string_buffer(w * h * 4)
        ok = ok and gdi32.GetDIBits(dc, bmp, 0, h, buf, head, 0)
        # by lozanovvv_
        return (w, h, buf.raw) if ok else None
    finally:
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(dc)
        user32.ReleaseDC(None, screen)


# ---------- программы ----------

ALIASES = {
    # by lozanovvv_
    "дискорд": "discord", "хром": "google chrome", "гугл хром": "google chrome",
    "телеграм": "telegram", "телеграмм": "telegram", "телега": "telegram",
    "стим": "steam", "спотифай": "spotify", "проводник": "file explorer",
    "блокнот": "notepad", "калькулятор": "calculator", "настройки": "settings",
    "параметры": "settings", "пейнт": "paint", "терминал": "terminal",
    "диспетчер задач": "task manager", "ворд": "word", "эксель": "excel",
    "обс": "obs studio", "эдж": "microsoft edge", "фаерфокс": "firefox",
    "вс код": "visual studio code", "клод": "claude", "фотошоп": "photoshop",
    "яндекс музыка": "яндекс музыка", "майнкрафт": "minecraft", "роблокс": "roblox",
}
# by lozanovvv_
_apps = {}
_apps_ready = threading.Event()


def load_apps():
    global _apps
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
             # by lozanovvv_
             "Get-StartApps | ConvertTo-Json -Compress"],
            capture_output=True, timeout=30, creationflags=NO_WINDOW).stdout
        data = json.loads(out.decode("utf-8", "replace") or "[]")
        data = [data] if isinstance(data, dict) else data
        _apps = {a["Name"].strip().lower(): (a["Name"], a["AppID"]) for a in data}
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        _apps = {}
    finally:
        _apps_ready.set()

# by lozanovvv_

def find_app(name):
    """Имена в «Пуске» зависят от языка Windows, поэтому пробуем все синонимы."""
    _apps_ready.wait(5)
    q = re.sub(r"[«»\"'.!?]", "", name).strip().lower()
    if not q:
        return None
    base = ALIASES.get(q, q)
    names = [q, base, *(k for k, v in ALIASES.items() if v == base)]
    for n in names:
        # by lozanovvv_
        if n in _apps:
            return _apps[n]
    for n in names:
        hits = [k for k in _apps if re.search(rf"(^|\W){re.escape(n)}", k)
                and not re.search(r"uninstall|удал", k)]
        if hits:
            return _apps[min(hits, key=len)]
    return None


# by lozanovvv_
def open_target(name):
    """Открывает программу из меню «Пуск» или веб-адрес. Произвольные файлы не запускает."""
    name = name.strip()
    if re.match(r"https?://\S+$", name, re.I):
        os.startfile(name)
        return name
    if re.match(r"(www\.)?[\w-]+(\.[\w-]+)*\.(com|ru|org|net|io|ai|gg|tv|me|dev|app)(/\S*)?$",
                name, re.I):
        os.startfile("https://" + name)
        return name
    # by lozanovvv_
    app = find_app(name)
    if not app:
        raise ValueError(f"программа «{name}» не найдена в меню «Пуск»")
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app[1]])
    return app[0]


# ---------- запуск самого Downdraft ----------

def alone():
    # by lozanovvv_
    """Замок одного экземпляра или None, если программа уже запущена."""
    mutex = kernel32.CreateMutexW(None, False, "Local\\Downdraft-lozanovvv")
    return None if ctypes.get_last_error() == 183 else (mutex or True)


def alert(text):
    user32.MessageBoxW(None, text, "Downdraft", 0x40)


def open_file(path):
    # by lozanovvv_
    os.startfile(path)
