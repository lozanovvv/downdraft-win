"""Наблюдение за человеком: горячая клавиша, двойной Esc, движение мыши."""
import ctypes
import math
import threading
import time
from ctypes import wintypes as wt

from . import win
from .config import log

# by lozanovvv_

class Hooks:
    TALK = {"f8": 0x77, "f9": 0x78, "mouse4": 1, "mouse5": 2}

    def __init__(self, hands, on_hotkey, on_stop, on_talk=lambda down: None):
        self.on_talk = on_talk
        self.talk_down = False
        self.hands, self.on_hotkey, self.on_stop = hands, on_hotkey, on_stop
        self.anchor = None
        self.last_esc = 0.0
        # by lozanovvv_
        self.esc_down = False

    def start(self, hotkey):
        from pynput import keyboard, mouse
        # возврат False только прячет событие от pynput, система его получает
        self.mouse = mouse.Listener(win32_event_filter=self._mouse)
        self.keys = keyboard.Listener(win32_event_filter=self._key)
        self.mouse.start()
        self.keys.start()
        self.hotkey_error = ""
        # by lozanovvv_
        ready = threading.Event()
        threading.Thread(target=self._hotkey, args=(hotkey, ready), daemon=True,
                         name="hotkey").start()
        ready.wait(2)
        return self.hotkey_error

    @staticmethod
    def _ours(data):
        return (data.dwExtraInfo or 0) == win.MAGIC

    # by lozanovvv_
    def _mouse(self, msg, data):
        if self._ours(data):
            self.anchor = None
            return False
        if msg in (0x020B, 0x020C) and self._talk_key("mouse", data.mouseData >> 16):
            self._talk(msg == 0x020B)
            self.mouse.suppress_event()     # браузер не уйдёт «назад»
        if msg not in (0x0200, 0x0202, 0x0205, 0x0208):     # щелчок или колесо
            self.hands.last_touch = time.monotonic()
        if self.hands.working:
            # by lozanovvv_
            pos, now = (data.pt.x, data.pt.y), time.monotonic()
            if msg != 0x0200:                       # щелчок или колесо
                self.hands.human_touched()
            elif not self.anchor or now - self.anchor[1] > 0.4:
                self.anchor = (pos, now)
            elif math.dist(pos, self.anchor[0]) > 14:   # не дрожание стола
                self.hands.human_touched()
        return False

    def _key(self, msg, data):
        # by lozanovvv_
        if self._ours(data):
            return False
        down = msg in (0x0100, 0x0104)
        if self._talk_key("f", data.vkCode):
            self._talk(down)
            self.keys.suppress_event()      # нажатие не дойдёт до других программ
        if down:
            self.hands.last_touch = time.monotonic()
        if data.vkCode == 0x1B:
            if down and not self.esc_down:
                # by lozanovvv_
                now = time.monotonic()
                if now - self.last_esc < 1.0:
                    self.last_esc = 0.0
                    self.on_stop()
                else:
                    self.last_esc = now
            self.esc_down = down
        elif down and self.hands.working:
            self.hands.human_touched()
        return False
    # by lozanovvv_

    def _talk_key(self, kind, code):
        cfg = self.hands.cfg
        key = cfg["talk_key"]
        return cfg["talk"] == "button" and key.startswith(kind) and self.TALK[key] == code

    def _talk(self, down):
        if down != self.talk_down:          # удержание повторяет нажатие, это не новое
            self.talk_down = down
            self.on_talk(down)
    # by lozanovvv_

    def _hotkey(self, combo, ready):
        try:
            keys = win.parse_keys(combo)
            mods = sum(win.MODIFIERS[k] for k in keys if k in win.MODIFIERS)
            main = [k for k in keys if k not in win.MODIFIERS]
            if len(main) != 1 or not mods:
                raise ValueError("нужны модификатор и одна клавиша")
            if not win.user32.RegisterHotKey(None, 1, mods | 0x4000, main[0]):
                raise ValueError("сочетание занято другой программой")
        # by lozanovvv_
        except ValueError as e:
            self.hotkey_error = f"Горячая клавиша {combo} не работает: {e}."
            log.warning(self.hotkey_error)
            ready.set()
            return
        ready.set()
        msg = wt.MSG()
        while win.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312:
                self.on_hotkey()
