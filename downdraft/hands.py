"""Руки: выполняют шаги, уступают человеку и мгновенно останавливаются."""
import math
import re
import sys
import threading
import time

from . import eyes, safety, win

PACE = {"slow": 0.45, "normal": 0.03, "fast": 0.0}
# by lozanovvv_


class Stopped(Exception):
    pass


class Yielded(Exception):
    """Человек сам взялся за мышь или клавиатуру."""


# by lozanovvv_
class Hands:
    def __init__(self, cfg, confirm, on_move=lambda x, y: None,
                 on_click=lambda x, y: None):
        self.cfg = cfg
        self.confirm = confirm      # функция(текст) -> bool, ждёт ответа человека
        self.on_move, self.on_click = on_move, on_click
        self.cancel = threading.Event()
        self.lock = threading.Lock()
        self.steer = threading.Event()  # человек добавил слова, пора свериться
        self.speaking = ""              # "mid" или "pause", пока фраза не закончена
        # by lozanovvv_
        self.last_human = 0.0
        self.working = False
        self.view = None
        self.target = None
        self.pages = []                 # вкладки, открытые только чтобы что-то узнать
        self.last_touch = 0.0           # любое нажатие человека, даже вне работы агента

    def human_touched(self):
        self.last_human = time.monotonic()

    # by lozanovvv_
    def _check(self):
        if self.cancel.is_set():
            raise Stopped()
        if self.last_human > self.batch_start:
            raise Yielded()

    def _sleep(self, seconds):
        end = time.monotonic() + seconds
        while True:
            self._check()
            # by lozanovvv_
            left = end - time.monotonic()
            if left <= 0:
                return
            time.sleep(min(left, 0.03))

    def wait_human(self):
        """Ждём, пока человек отпустит мышь на 1,2 секунды."""
        while time.monotonic() - self.last_human < 1.2:
            if self.cancel.is_set():
                raise Stopped()
            # by lozanovvv_
            time.sleep(0.05)

    def look(self):
        self.view = eyes.look()
        return self.view

    def run(self, steps):
        """Выполняет пачку шагов. Возвращает (что сделано, новый взгляд на экран)."""
        with self.lock:
            done, note, moved = [], "", False
            # by lozanovvv_
            self.batch_start = time.monotonic()
            self.working = True
            self.target = None
            try:
                self._check()
                win.yield_focus()
                if self.view is None:
                    self.look()
                for n, step in enumerate(steps, 1):
                    self._check()
                    # by lozanovvv_
                    if moved and any(step.get(k) is not None for k in ("id", "x")):
                        note = "The window changed. Look at the new screen before clicking."
                        break
                    self._refresh_window()
                    if self.steer.is_set():
                        note = "Stopped before the remaining steps: the user has added words."
                        break
                    label = safety.risk_of(step, self.view)
                    if self.speaking and (label or not safety.harmless(step, self.speaking)):
                        note = f"Step {n} was held back until the user finishes the sentence."
                        # by lozanovvv_
                        break
                    if safety.needs_yes(label, self.cfg.get("allow_all")) \
                            and not self._approve(label, step):
                        note = f"Step {n}: the user refused. Do not retry it another way."
                        break
                    done.append(f"{n}. {self._do(step)}")
                    moved = moved or step["do"] in ("open", "window")
                    self._sleep(PACE.get(self.cfg["pace"], 0.03))
            except Yielded:
                win.release_all()
                # by lozanovvv_
                self.working = False
                self.wait_human()
                note = ("The user moved the mouse or typed, so the remaining steps were "
                        "skipped. Check the screen and continue only what is still needed.")
            except Stopped:
                win.release_all()
                raise
            except (ValueError, KeyError, TypeError, RuntimeError, OSError) as e:
                win.release_all()
                note = f"Step {len(done) + 1} failed: {e}"
            # by lozanovvv_
            finally:
                self.working = False
            eyes.settle()
            eyes.forget()
            view = self.look()
            self._note_page()
            return "\n".join([*done, note]).strip(), view

    def _note_page(self):
        """Запоминает заголовок своей страницы: по нему она узнаётся при закрытии."""
        # by lozanovvv_
        front = win.foreground()
        if self.pages and front and front.hwnd == self.pages[-1]["hwnd"]:
            self.pages[-1]["title"] = front.title

    def tidy(self):
        """Закрывает вкладки, которые агент открыл для поиска ответа.

        Чужую вкладку закрыть хуже, чем оставить свою. Поэтому при любом сомнении
        страница остаётся: человек что-то нажимал, окно или заголовок уже другие."""
        with self.lock:
            # by lozanovvv_
            pages, self.pages = self.pages, []
            closed, back = 0, pages[0]["back"] if pages else None
            while pages:
                page, front = pages.pop(), win.foreground()
                if not page["title"] or self.last_touch > page["at"] or not front \
                        or front.hwnd != page["hwnd"] or front.title != page["title"]:
                    break
                win.press(win.CMD + "+w")
                closed += 1
                time.sleep(0.35)
            # by lozanovvv_
            if closed and back and self.last_touch < time.monotonic() - 1:
                now = win.foreground()
                if not now or now.hwnd != back.hwnd:
                    win.focus(back.hwnd)
            return closed

    def _refresh_window(self):
        """Проверка опасности смотрит на окно, активное сейчас, а не в начале пачки."""
        self.view.window = win.foreground()
        self.view.exe = win.exe_name(self.view.window.pid) if self.view.window else ""
    # by lozanovvv_

    def _approve(self, label, step):
        what = step.get("why") or self._name(step)
        ok = self.confirm(f"Подтвердите {label}: {what}")
        if self.cancel.is_set():
            raise Stopped()
        # нажатие кнопки «Да» не считается вмешательством в работу
        self.batch_start = time.monotonic()
        win.yield_focus()
        return ok
    # by lozanovvv_

    def _name(self, step):
        if step.get("id") is not None:
            return f"«{self.view.get(step['id']).name}»"
        return step.get("keys") or step.get("text") or step["do"]

    def _target(self, step, a="x", b="y"):
        if step.get("id") is not None and a == "x":
            return self.view.get(step["id"]).center
        if step.get(a) is None or step.get(b) is None:
            # by lozanovvv_
            raise ValueError("нужен id или координаты x, y")
        return self.view.to_screen(step[a], step[b])

    def _await_change(self):
        """Ждёт, пока экран изменится и успокоится: загрузка страницы, окно, результат."""
        w, began = eyes.watcher, time.monotonic()
        if w is None or not w.live:
            self._sleep(1)
            return "waited"
        while w.changed < began:
            # by lozanovvv_
            self._sleep(0.03)
            if time.monotonic() - began > 8:
                return "waited 8 s, nothing changed"
        calm = time.monotonic()
        while not w.still(0.3) and time.monotonic() - calm < 3:
            self._sleep(0.03)
        return "screen changed"

    BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe",
                "browser.exe", "vivaldi.exe", "google chrome", "safari", "firefox", "opera",
                # by lozanovvv_
                "brave browser", "microsoft edge", "yandex", "vivaldi", "arc"}

    def _opened(self, name, before, top):
        """Ищет окно запущенной программы: новое, поднятое или уже открытое."""
        web = "://" in name or "." in name and " " not in name
        for tick in range(120):                 # до 6 секунд
            self._sleep(0.05)
            now = win.app_windows()
            fresh = [w for w in now if w.hwnd not in before]
            if fresh:
                # by lozanovvv_
                self._sleep(0.12)               # окно дорисовывается
                return fresh[0]
            front = win.foreground()
            if front and top and front.hwnd != top.hwnd:
                return front
            if tick >= 20:                      # секунду ждём новое, затем берём открытое
                for w in now:
                    if name.lower() in w.title.lower() or \
                            web and win.exe_name(w.pid) in self.BROWSERS:
                        return w
        # by lozanovvv_
        return None

    def _in_target(self):
        """Клавиши идут только в то окно, которое открывал агент."""
        front = win.foreground()
        if self.target and front and front.pid != self.target:
            raise RuntimeError("активно другое окно, ввод остановлен")

    def _glide(self, x, y):
        """Плавный ход курсора: человек видит, куда идёт агент."""
        # by lozanovvv_
        x0, y0 = win.cursor()
        dist = math.hypot(x - x0, y - y0)
        span = {"slow": 0.5, "normal": 0.09, "fast": 0.0}.get(self.cfg["pace"], 0.09)
        frames = int(span * 90) if dist > 8 else 0
        for i in range(1, frames + 1):
            self._check()
            t = i / frames
            t = 1 - (1 - t) ** 3
            px, py = round(x0 + (x - x0) * t), round(y0 + (y - y0) * t)
            win.move(px, py)
            # by lozanovvv_
            self.on_move(px, py)
            time.sleep(1 / 90)
        win.move(x, y)
        self.on_move(x, y)

    def _by_key(self, text):
        """Посимвольный ввод. Медленный: новые программы путают буквы при спешке."""
        chat = safety.is_chat(self.view)
        for n, ch in enumerate(text):
            self._check()
            # by lozanovvv_
            if n % 8 == 0:
                self._in_target()
            if ch == "\n":
                # в мессенджере Enter отправляет сообщение, а нужен перенос строки
                win.press("shift+enter" if chat else "enter")
            elif ch == "\t":
                win.press("tab")
            else:
                win.type_char(ch)
            time.sleep(0.03)
    # by lozanovvv_

    def _do(self, s):
        kind = s["do"]
        if kind == "click":
            self.target = None          # щелчок может законно сменить окно
            x, y = self._target(s)
            if win.is_own(x, y):
                raise ValueError("это окно самого Downdraft, его нажимает только человек")
            btn = s.get("button", "left")
            if btn not in win.BUTTONS:
                # by lozanovvv_
                raise ValueError(f"нет кнопки мыши {btn}")
            self._glide(x, y)
            self.on_click(x, y)
            for _ in range(min(max(int(s.get("count", 1)), 1), 3)):
                self._check()
                win.button(btn, True)
                time.sleep(0.02)
                win.button(btn, False)
                time.sleep(0.04)
            return "clicked"
        # by lozanovvv_
        if kind == "type":
            if s.get("id") is not None or s.get("x") is not None:
                self._do({**s, "do": "click"})
                self._sleep(0.08)
            field = self.view.get(s["id"]) if s.get("id") is not None else None
            if (field and field.password) or eyes.reader.password_focused():
                raise ValueError("это поле пароля, его заполняет только человек")
            self._in_target()
            if s.get("clear"):
                win.press(win.CMD + "+a")
                # by lozanovvv_
                win.press("backspace")
            text = str(s["text"]).replace("\r\n", "\n")
            saved = None if s.get("by_key") else win.clipboard_text()
            if saved is None:       # в буфере картинка или файлы: их не трогаем
                self._by_key(text)
                return "typed"
            win.set_clipboard(text.replace("\n", "\r\n") if sys.platform == "win32"
                              else text)
            try:
                self._in_target()
                # by lozanovvv_
                win.press(win.CMD + "+v")
                time.sleep(0.12)    # программа читает буфер не мгновенно
            finally:
                win.set_clipboard(saved)
            return "typed"
        if kind == "key" and self.pages:
            keys = str(s.get("keys", "")).lower().replace(" ", "")
            if re.fullmatch(r"(ctrl|cmd)\+(w|f4)", keys):
                self.pages.pop()        # модель закрыла страницу сама
            elif re.fullmatch(r"(ctrl|cmd)\+(shift\+)?(t|n|tab|pageup|pagedown|\d|\[|\])", keys):
                # by lozanovvv_
                self.pages.clear()      # вкладка сменилась: какая теперь наша, неизвестно
        if kind == "key":
            hold = min(max(float(s.get("seconds") or 0), 0.0), 15.0)
            for _ in range(min(max(int(s.get("count", 1)), 1), 50)):
                self._check()
                self._in_target()
                if hold:
                    with win.held(s["keys"]):
                        self._sleep(hold)       # «стоп» и рука человека сразу отпускают
                else:
                    # by lozanovvv_
                    win.press(s["keys"])
                time.sleep(0.02)
            if re.search(r"alt|win|cmd|command|option", s["keys"], re.I):
                self.target = None      # alt+tab и win+… сами меняют окно
            deaf = ("; the system may be dropping the keys (administrator window or missing "
                    "permission): check the screen" if win.guarded() else "")
            return f"{'held' if hold else 'pressed'} {s['keys']}{deaf}"
        if kind == "scroll":
            if s.get("id") is not None or s.get("x") is not None:
                self._glide(*self._target(s))
            # by lozanovvv_
            amount = max(-30, min(30, int(s.get("amount", -5))))
            for _ in range(abs(amount)):
                self._check()
                win.wheel(1 if amount > 0 else -1, bool(s.get("horizontal")))
                time.sleep(0.012)
            return "scrolled"
        if kind == "drag":
            start, end = self._target(s), self._target(s, "x2", "y2")
            if win.is_own(*start) or win.is_own(*end):
                raise ValueError("это окно самого Downdraft, его трогает только человек")
            # by lozanovvv_
            self._glide(*start)
            win.button("left", True)
            try:
                time.sleep(0.08)
                for i in range(1, 25):
                    self._check()
                    px = round(start[0] + (end[0] - start[0]) * i / 24)
                    py = round(start[1] + (end[1] - start[1]) * i / 24)
                    win.move(px, py)
                    self.on_move(px, py)
                    # by lozanovvv_
                    time.sleep(0.012)
                time.sleep(0.06)
            finally:
                win.button("left", False)
            return "dragged"
        if kind == "open":
            before = {w.hwnd for w in win.app_windows()}
            top = win.foreground()
            name = win.open_target(s["name"])
            w = self._opened(name, before, top)
            # by lozanovvv_
            if not w or not win.focus(w.hwnd):
                raise RuntimeError(f"окно «{name}» не вышло на передний план")
            self.target = w.pid
            if s.get("lookup") and "." in name and win.exe_name(w.pid) in self.BROWSERS:
                self.pages.append({"hwnd": w.hwnd, "title": "", "back": top,
                                   "at": time.monotonic()})
            return f"opened {name}"
        if kind == "window":
            q = s["name"].lower()
            for w in win.app_windows():
                # by lozanovvv_
                if q in w.title.lower():
                    if not win.focus(w.hwnd):
                        raise RuntimeError("система не дала переключить окно")
                    self.target = w.pid
                    return f"switched to {w.title}"
            raise ValueError(f"окно «{s['name']}» не найдено")
        if kind == "wait" and s.get("until") == "change":
            return self._await_change()
        if kind == "wait":
            self._sleep(min(float(s.get("seconds", 0.5)), 1.5))
            # by lozanovvv_
            return "waited"
        raise ValueError(f"неизвестное действие {kind}")
