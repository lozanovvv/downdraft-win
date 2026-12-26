"""Наблюдение за человеком на Mac: вызов, двойной Esc, кнопка разговора, мышь."""
import math
import threading
import time

import Quartz as Q

from . import mac
from .config import log

# by lozanovvv_
EVENTS = (Q.kCGEventKeyDown, Q.kCGEventKeyUp, Q.kCGEventFlagsChanged, Q.kCGEventMouseMoved,
          Q.kCGEventLeftMouseDown, Q.kCGEventRightMouseDown, Q.kCGEventOtherMouseDown,
          Q.kCGEventOtherMouseUp, Q.kCGEventLeftMouseDragged, Q.kCGEventScrollWheel)


class Hooks:
    KEYS = {"f8": 100, "f9": 101, "ropt": 61}
    MOUSE = {"mouse4": 3, "mouse5": 4}

    def __init__(self, hands, on_hotkey, on_stop, on_talk=lambda down: None):
        # by lozanovvv_
        self.hands, self.on_hotkey, self.on_stop, self.on_talk = \
            hands, on_hotkey, on_stop, on_talk
        self.talk_down = False
        self.anchor = None
        self.last_esc = 0.0
        self.tap = None
        self.problem = ""

    def start(self, hotkey):
        try:
            # by lozanovvv_
            keys = mac.parse_keys(hotkey)
            self.flags = sum(mac.MODIFIERS[k] for k in keys if k in mac.MODIFIERS)
            main = [k for k in keys if k not in mac.MODIFIERS]
            if len(main) != 1 or not self.flags:
                raise ValueError("нужны модификатор и одна клавиша")
            self.key = main[0]
        except ValueError as e:
            return f"Горячая клавиша {hotkey} не работает: {e}."
        ready = threading.Event()
        threading.Thread(target=self._run, args=(ready,), daemon=True, name="hooks").start()
        # by lozanovvv_
        ready.wait(3)
        return self.problem

    def _run(self, ready):
        mask = 0
        for e in EVENTS:
            mask |= 1 << e
        self.tap = Q.CGEventTapCreate(Q.kCGSessionEventTap, Q.kCGHeadInsertEventTap,
                                      Q.kCGEventTapOptionDefault, mask, self._event, None)
        if self.tap is None:
            # by lozanovvv_
            self.problem = "Нужны разрешения: System Settings, Privacy & Security, " \
                           "Accessibility и Screen Recording. Затем перезапустите Downdraft."
            log.warning("event tap refused")
            ready.set()
            return
        source = Q.CFMachPortCreateRunLoopSource(None, self.tap, 0)
        Q.CFRunLoopAddSource(Q.CFRunLoopGetCurrent(), source, Q.kCFRunLoopCommonModes)
        Q.CGEventTapEnable(self.tap, True)
        ready.set()
        Q.CFRunLoopRun()
    # by lozanovvv_

    def _event(self, proxy, kind, event, _):
        """None прячет событие от остальных программ."""
        try:
            return None if self._look(kind, event) else event
        except Exception as e:
            log.info("hook: %r", e)
            return event

    def _look(self, kind, event):
        # by lozanovvv_
        if kind in (Q.kCGEventTapDisabledByTimeout, Q.kCGEventTapDisabledByUserInput):
            Q.CGEventTapEnable(self.tap, True)
            return False
        if Q.CGEventGetIntegerValueField(event, Q.kCGEventSourceUserData) == mac.MAGIC:
            self.anchor = None
            return False
        cfg = self.hands.cfg
        by_button = cfg["talk"] == "button"
        if kind in (Q.kCGEventKeyDown, Q.kCGEventKeyUp, Q.kCGEventFlagsChanged):
            code = Q.CGEventGetIntegerValueField(event, Q.kCGKeyboardEventKeycode)
            # by lozanovvv_
            down = kind == Q.kCGEventKeyDown
            if by_button and self.KEYS.get(cfg["talk_key"]) == code:
                if kind == Q.kCGEventFlagsChanged:
                    down = bool(Q.CGEventGetFlags(event) & Q.kCGEventFlagMaskAlternate)
                self._talk(down)
                return True
            if kind == Q.kCGEventFlagsChanged:
                return False
            if down:
                self.hands.last_touch = time.monotonic()
            # by lozanovvv_
            again = Q.CGEventGetIntegerValueField(event, Q.kCGKeyboardEventAutorepeat)
            held = Q.CGEventGetFlags(event) & sum(mac.MODIFIERS.values())
            if code == self.key and held == self.flags:
                if down and not again:
                    self.on_hotkey()
                return True
            if code == mac.VK["esc"]:
                if down and not again:
                    now = time.monotonic()
                    if now - self.last_esc < 1.0:
                        # by lozanovvv_
                        self.last_esc = 0.0
                        self.on_stop()
                    else:
                        self.last_esc = now
            elif down and self.hands.working:
                self.hands.human_touched()
            return False
        if kind in (Q.kCGEventOtherMouseDown, Q.kCGEventOtherMouseUp):
            number = Q.CGEventGetIntegerValueField(event, Q.kCGMouseEventButtonNumber)
            if by_button and self.MOUSE.get(cfg["talk_key"]) == number:
                # by lozanovvv_
                self._talk(kind == Q.kCGEventOtherMouseDown)
                return True
        if kind in (Q.kCGEventLeftMouseDown, Q.kCGEventRightMouseDown, Q.kCGEventOtherMouseDown,
                    Q.kCGEventScrollWheel):
            self.hands.last_touch = time.monotonic()
        if self.hands.working:
            p, now = Q.CGEventGetLocation(event), time.monotonic()
            pos = (p.x, p.y)
            if kind not in (Q.kCGEventMouseMoved, Q.kCGEventLeftMouseDragged):
                self.hands.human_touched()
            # by lozanovvv_
            elif not self.anchor or now - self.anchor[1] > 0.4:
                self.anchor = (pos, now)
            elif math.dist(pos, self.anchor[0]) > 14:
                self.hands.human_touched()
        return False

    def _talk(self, down):
        if down != self.talk_down:
            self.talk_down = down
            self.on_talk(down)
