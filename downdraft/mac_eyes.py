"""Чтение кнопок и полей активного окна через Accessibility macOS."""
import time

from ApplicationServices import (AXUIElementCopyMultipleAttributeValues,
                                 AXUIElementCreateApplication, AXUIElementCreateSystemWide,
                                 AXUIElementSetAttributeValue, AXUIElementSetMessagingTimeout,
                                 AXValueGetType, AXValueGetValue)

from Foundation import NSArray

# by lozanovvv_
from . import mac

KINDS = {
    "AXButton": "Button", "AXCheckBox": "CheckBox", "AXRadioButton": "Radio",
    "AXPopUpButton": "ComboBox", "AXComboBox": "ComboBox", "AXTextField": "Edit",
    "AXTextArea": "Edit", "AXSearchField": "Edit", "AXLink": "Link", "AXMenuItem": "MenuItem",
    "AXMenuBarItem": "MenuItem", "AXMenuButton": "Button", "AXSlider": "Slider", "AXTab": "Tab",
    "AXCell": "DataItem", "AXRow": "ListItem", "AXDisclosureTriangle": "Button",
    "AXIncrementor": "Spinner", "AXImage": "Button",
}
# by lozanovvv_
NAMES = ["AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPosition", "AXSize",
         "AXChildren", "AXEnabled", "AXPlaceholderValue"]
_woken = set()


def _pair(value):
    """Точка или размер из обёртки AXValue."""
    if value is None:
        return None
    try:
        # by lozanovvv_
        ok, got = AXValueGetValue(value, AXValueGetType(value), None)
        return tuple(got) if ok else None
    except (TypeError, ValueError):
        return None


def _many(value):
    """Дочерние элементы приходят как NSArray, это не list и не tuple."""
    return list(value) if isinstance(value, (NSArray, list, tuple)) else []

# by lozanovvv_

def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _inner_name(children, depth=2):
    """У строк и ячеек имя лежит во вложенном тексте."""
    for child in children[:6]:
        error, v = AXUIElementCopyMultipleAttributeValues(
            child, ["AXValue", "AXTitle", "AXChildren"], 0, None)
        # by lozanovvv_
        if error or not v:
            continue
        name = _text(v[0]) or _text(v[1])
        if not name and depth:
            name = _inner_name(_many(v[2]), depth - 1)
        if name:
            return name
    return ""


# by lozanovvv_
def scan(hwnds, limit=0.8):
    began, out = time.monotonic(), []
    found = {w.hwnd: w for w in mac.windows()}
    w = next((found[h] for h in hwnds if h in found), None)
    if not w:
        return out
    app = AXUIElementCreateApplication(w.pid)
    AXUIElementSetMessagingTimeout(app, 0.3)
    if w.pid not in _woken:             # Chrome и программы на Electron ждут этой просьбы
        _woken.add(w.pid)
        # by lozanovvv_
        AXUIElementSetAttributeValue(app, "AXManualAccessibility", True)
        AXUIElementSetAttributeValue(app, "AXEnhancedUserInterface", True)
    front = mac.attribute(app, "AXFocusedWindow") or mac.attribute(app, "AXMainWindow")
    bar = mac.attribute(app, "AXMenuBar")
    queue = [x for x in (front, bar) if x is not None]
    seen = 0
    while queue and seen < 2500 and time.monotonic() - began < limit:
        node = queue.pop(0)
        seen += 1
        error, v = AXUIElementCopyMultipleAttributeValues(node, NAMES, 0, None)
        # by lozanovvv_
        if error or not v:
            continue
        role, sub, title, about, value, at, size, children, enabled, hint = v
        children = _many(children)
        if role != "AXMenuBarItem":     # закрытые меню не разворачиваем
            queue.extend(children[:200])
        kind = KINDS.get(role)
        if not kind or enabled is False or enabled == 0:
            continue
        at, size = _pair(at), _pair(size)
        # by lozanovvv_
        if not at or not size or size[0] < 4 or size[1] < 4:
            continue
        secret = sub == "AXSecureTextField"
        name = _text(title) or _text(about) or _text(hint)
        if not name and kind in ("ListItem", "DataItem", "Button", "Link", "Tab"):
            name = _inner_name(children)
        rect = (int(at[0]), int(at[1]), int(at[0] + size[0]), int(at[1] + size[1]))
        out.append((kind, name, rect, secret,
                    _text(value) if kind in ("Edit", "ComboBox") and not secret else ""))
    return out
# by lozanovvv_


def password_focused():
    node = mac.attribute(AXUIElementCreateSystemWide(), "AXFocusedUIElement")
    return node is not None and mac.attribute(node, "AXSubrole") == "AXSecureTextField"
