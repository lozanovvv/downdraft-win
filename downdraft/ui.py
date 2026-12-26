"""Панель, подсказки поверх окон и значок в трее.

Образ: иллюминатор на высоте. Внутри закатное небо; голос поднимает ветер вокруг стекла,
а во время работы облака летят вверх, как при падении.
"""
import math
import random
import sys
import time
from pathlib import Path
# by lozanovvv_

import numpy as np
from PySide6.QtCore import (QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation,
                            Signal)
from PySide6.QtGui import (QAction, QActionGroup, QColor, QCursor, QFont, QFontDatabase,
                           QFontMetricsF, QIcon, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import (QAbstractButton, QApplication, QMenu,
                               QSystemTrayIcon, QWidget)

# by lozanovvv_
from . import eyes
from .words import tr

LIGHT = {"face": "#fdfdfc", "edge": "#ffffff", "ink": "#13212c", "soft": "#647480",
         "hover": "#edf0f1", "line": "#e3e8ea", "solid": "#13212c", "on_solid": "#ffffff",
         "shade": 60}
DARK = {"face": "#17222b", "edge": "#33434f", "ink": "#f1f5f6", "soft": "#93a5b1",
        "hover": "#24323d", "line": "#2a3945", "solid": "#f1f5f6", "on_solid": "#13212c",
        "shade": 120}
SOCK = "#ffc83d"            # жёлтый ветроуказателя: виден на любом фоне
# by lozanovvv_
DOT, OPEN, EDGE = 44, 372, 30      # индикатор, раскрытая плашка и поле под тень
ROOM = 540                         # запас окна вниз; пустое место пропускает щелчки
SHEET, ROW, FIT = 316, 32, 13       # настройки: ширина, высота строки, строк на странице
_family = "Segoe UI"
MAC = sys.platform == "darwin"

BRAINS = [("claude", "Claude"), ("codex", "Codex (ChatGPT)"), ("gemini", "Gemini"),
          ("deepseek", "DeepSeek, платно"), ("grok", "Grok, платно"), ("qwen", "Qwen, платно"),
          ("kimi", "Kimi, платно"), ("glm", "GLM, платно"), ("mistral", "Mistral, платно"),
          ("openrouter", "OpenRouter"), ("ollama", "Ollama, на этом ПК")]
# by lozanovvv_
BIG = {"claude", "codex", "gemini"}     # остальные лежат в «Другие»
ACCESS = [("plan", "По подписке"), ("api", "По API-ключу, платно")]
# Одни и те же настройки показывают и кружок, и трей.
CHOICES = [
    ("talk", "Разговор", [("open", "Слушать всегда"), ("button", "Говорить по кнопке")]),
    ("talk_key", "Кнопка разговора", [("f8", "F8"), ("f9", "F9"),
                                      ("mouse4", "Мышь, «назад»"), ("mouse5", "Мышь, «вперёд»"),
                                      *([("ropt", "Правый Option")] if MAC else [])]),
    ("engine", "Мозг", BRAINS), ("claude_access", "Подключение", ACCESS),
    ("codex_access", "Подключение", ACCESS), ("backup", "Запасные ИИ", BRAINS),
    # by lozanovvv_
    ("mode", "Модель", [("fast", "Быстрая"), ("normal", "Обычная"), ("smart", "Самая умная")]),
    ("think", "Как думает", [("auto", "Автоматически"), ("off", "Отвечает сразу"),
                             ("some", "Недолго думает"), ("deep", "Думает тщательно")]),
    ("language", "Язык речи", [("auto", "Русский и английский"), ("ru", "Русский"),
                               ("en", "Английский")]),
    ("hearing", "Распознавание", [("fast", "Быстрое"), ("exact", "Точное"),
                                  ("max", "Максимальное (3 ГБ)")]),
    ("voice", "Голос ответа", [("off", "Выключен"), ("dmitri", "Дмитрий"), ("denis", "Денис"),
                               ("ruslan", "Руслан"), ("irina", "Ирина"),
                               ("system", "Голос Mac" if MAC else "Голос Windows")]),
    # by lozanovvv_
    ("interface", "Язык программы", [("ru", "Русский"), ("en", "English")]),
    ("pace", "Скорость курсора", [("slow", "Медленно"), ("normal", "Обычно"),
                                  ("fast", "Мгновенно")]),
    ("microphone", "Микрофон", [(None, "Системный")]),
]
SWITCHES = [("allow_all", "Всё разрешать"),
            ("autostart", "Запускать вместе с " + ("Mac" if MAC else "Windows")),
            ("on_stream", "Видно на демонстрации экрана"),
            ("updates", "Обновлять автоматически")]
# то, что меняют редко, живёт на странице «Ещё»
# by lozanovvv_
MORE = {"interface", "language", "pace", "microphone", "autostart", "on_stream", "updates"}


def key_name(key):
    return tr(next(dict(o)[key] for k, _, o in CHOICES if k == "talk_key"))


def ratio(screen):
    """Windows считает экран в пикселях, Mac и Qt в точках."""
    return 1.0 if MAC else screen.devicePixelRatio()
# by lozanovvv_


def choices(mics):
    return [(k, title, options + mics if k == "microphone" else options)
            for k, title, options in CHOICES]


def named(names):
    """Варианты модели вместе с именами: «Быстрая, Haiku»."""
    plain = next(o for k, _, o in CHOICES if k == "mode")
    # by lozanovvv_
    return [(v, f"{label}, {names[v]}" if names.get(v) else label) for v, label in plain]


def load_fonts():
    global _family
    for f in sorted((Path(__file__).parent / "fonts").glob("*.ttf")):
        n = QFontDatabase.addApplicationFont(str(f))
        names = QFontDatabase.applicationFontFamilies(n) if n >= 0 else []
        if names:
            _family = "Onest" if "Onest" in names else names[0]
# by lozanovvv_


def font(px, weight=QFont.Normal):
    f = QFont(_family)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f


# by lozanovvv_
def theme():
    dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    return DARK if dark else LIGHT


def alpha(color, a):
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, a)))
    return c

# by lozanovvv_

def dress_menu(menu):
    t = theme()
    menu.setWindowFlags(menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
    menu.setAttribute(Qt.WA_TranslucentBackground)
    menu.setStyleSheet(
        f"QMenu {{ background: {t['face']}; border: 1px solid {t['line']}; border-radius: 14px;"
        f" padding: 7px; color: {t['ink']}; font-family: '{_family}'; font-size: 13px; }}"
        f"QMenu::item {{ padding: 8px 26px 8px 14px; border-radius: 9px; }}"
        f"QMenu::item:selected {{ background: {t['hover']}; }}"
        # by lozanovvv_
        f"QMenu::item:checked {{ font-weight: 600; }}"
        f"QMenu::separator {{ height: 1px; background: {t['line']}; margin: 6px 12px; }}")


# ---------- небо ----------

def _clouds(size, seed, cover, power):
    """Бесшовная облачная текстура: шум со спектром настоящих облаков."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None]      # облака вытянуты по горизонтали
    # by lozanovvv_
    fx = np.fft.fftfreq(size)[None, :] * 2.1
    r = np.hypot(fx, fy)
    r[0, 0] = 1
    spectrum = np.fft.fft2(rng.normal(size=(size, size))) / r ** power
    spectrum[0, 0] = 0
    n = np.real(np.fft.ifft2(spectrum))
    n = (n - n.mean()) / n.std()
    density = np.clip((n - cover) / 1.5, 0, 1)
    density = density * density * (3 - 2 * density)
    # свет снизу слева: сравниваем плотность со сдвинутой копией
    # by lozanovvv_
    lit = np.clip(0.55 + 1.6 * (density - np.roll(density, (-size // 22, size // 30), (0, 1))),
                  0, 1)[..., None]
    warm, cool = np.array([255, 243, 228]), np.array([196, 142, 152])
    rgb = warm * lit + cool * (1 - lit)
    a = (density * 0.96)[..., None]
    px = np.concatenate([rgb * a, a * 255], axis=2).astype(np.uint8).copy()
    return QImage(px.data, size, size, size * 4, QImage.Format_RGBA8888_Premultiplied).copy()


class Sky:
    # by lozanovvv_
    """Иллюминатор. Рисуется в любом размере: в панели и на значке."""
    far = near = None

    def __init__(self):
        if Sky.far is None:
            Sky.far = _clouds(256, 11, 0.15, 1.7)
            Sky.near = _clouds(256, 4, 0.35, 1.9)
        self.drift = 0.0
        self.fall = 0.0

    # by lozanovvv_
    def paint(self, p, c, r, dim=0.0):
        disc = QPainterPath()
        disc.addEllipse(c, r, r)
        p.save()
        p.setClipPath(disc)
        air = QLinearGradient(c.x(), c.y() - r, c.x(), c.y() + r)
        for at, col in ((0, "#123a5a"), (0.34, "#3f7391"), (0.60, "#d99a8c"),
                        (0.80, "#ffb27d"), (1, "#ffe0a8")):
            air.setColorAt(at, QColor(col))
        p.fillPath(disc, air)
        # by lozanovvv_
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for tex, scale, pace, op in ((Sky.far, 2.5, 0.45, 0.75), (Sky.near, 3.6, 1.0, 1.0)):
            side = r * scale
            x = c.x() - r - (self.drift * pace * r * 0.05) % side
            y = c.y() - r - (self.fall * pace * r * 1.5) % side
            p.setOpacity(op)
            for ix in (0, 1):
                for iy in (0, 1):
                    p.drawImage(QRectF(x + ix * side, y + iy * side, side + 0.5, side + 0.5), tex)
        p.setOpacity(1)
        # by lozanovvv_
        # стекло: тень по краю, мягкий блик сверху
        rim = QRadialGradient(c, r)
        rim.setColorAt(0.72, QColor(10, 30, 45, 0))
        rim.setColorAt(1.0, QColor(10, 30, 45, 105))
        p.fillPath(disc, rim)
        gloss = QRadialGradient(QPointF(c.x() - r * 0.32, c.y() - r * 0.62), r * 0.75)
        gloss.setColorAt(0, QColor(255, 255, 255, 120))
        gloss.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillPath(disc, gloss)
        if dim:
            # by lozanovvv_
            p.fillPath(disc, alpha("#8b979e", dim))
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 90), max(1.0, r * 0.045)))
        p.drawEllipse(c, r - r * 0.03, r - r * 0.03)


def icon():
    ico = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        # by lozanovvv_
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        sky = Sky()
        sky.fall = 0.35
        c = QPointF(size / 2, size / 2)
        sky.paint(p, c, size * 0.48)
        p.setBrush(QColor("#ffffff"))
        p.setPen(QPen(QColor("#13212c"), size * 0.035, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        # by lozanovvv_
        p.translate(size * 0.36, size * 0.33)
        p.drawPath(pointer(size * 0.42))
        p.end()
        ico.addPixmap(pm)
    return ico


def pointer(s):
    """Курсор агента: скруглённый клин, остриё в точке (0, 0)."""
    path = QPainterPath(QPointF(0.03 * s, 0.10 * s))
    # by lozanovvv_
    path.quadTo(0, 0, 0.10 * s, 0.03 * s)
    path.lineTo(0.90 * s, 0.34 * s)
    path.quadTo(1.0 * s, 0.39 * s, 0.90 * s, 0.45 * s)
    path.lineTo(0.57 * s, 0.57 * s)
    path.lineTo(0.45 * s, 0.90 * s)
    path.quadTo(0.39 * s, 1.0 * s, 0.34 * s, 0.90 * s)
    path.closeSubpath()
    return path


# by lozanovvv_
# ---------- элементы панели ----------

class Glyph(QAbstractButton):
    """Круглая кнопка со значком."""

    def __init__(self, parent, kind, tip, solid=False):
        super().__init__(parent)
        tip = tr(tip)
        self.kind, self.solid = kind, solid
        self.setFixedSize(34, 34)
        # by lozanovvv_
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tip)
        self.setAccessibleName(tip)

    def set_kind(self, kind, tip):
        tip = tr(tip)
        self.kind = kind
        self.setToolTip(tip)
        self.setAccessibleName(tip)
        self.update()
    # by lozanovvv_

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # by lozanovvv_
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        p.setPen(QPen(QColor(SOCK), 2) if self.hasFocus() else Qt.NoPen)
        if self.solid:
            p.setBrush(alpha(t["solid"], 0.82 if self.underMouse() else 1))
        else:
            p.setBrush(QColor(t["hover"]) if self.underMouse() or self.isDown() else Qt.NoBrush)
        p.drawEllipse(r)
        ink = QColor(t["on_solid"] if self.solid else t["ink"])
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        # by lozanovvv_
        p.translate(17, 17)
        if self.kind in ("mic", "mute"):
            if self.kind == "mute":
                p.setOpacity(0.55)
            p.drawRoundedRect(QRectF(-2.9, -8.2, 5.8, 10.6), 2.9, 2.9)
            p.drawArc(QRectF(-6, -5.4, 12, 11), 200 * 16, 140 * 16)
            p.drawLine(QPointF(0, 5.8), QPointF(0, 8.2))
            if self.kind == "mute":
                p.setOpacity(1)
                p.setPen(QPen(QColor(t["face"]), 4.5, Qt.SolidLine, Qt.RoundCap))
                # by lozanovvv_
                p.drawLine(QPointF(-7, -7), QPointF(7, 7))
                p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(-7, -7), QPointF(7, 7))
        elif self.kind == "stop":
            p.setPen(Qt.NoPen)
            p.setBrush(ink)
            p.drawRoundedRect(QRectF(-5, -5, 10, 10), 2.6, 2.6)
        elif self.kind == "close":
            p.drawPolyline(QPolygonF([QPointF(-5.2, 2.4), QPointF(0, -2.8), QPointF(5.2, 2.4)]))
        elif self.kind == "open":
            # by lozanovvv_
            p.drawPolyline(QPolygonF([QPointF(-5.2, -2.4), QPointF(0, 2.8), QPointF(5.2, -2.4)]))
        elif self.kind == "back":
            p.drawPolyline(QPolygonF([QPointF(2.4, -5.2), QPointF(-2.8, 0), QPointF(2.4, 5.2)]))


class Word(QAbstractButton):
    """Кнопка ответа."""

    def __init__(self, parent, text, solid):
        super().__init__(parent)
        # by lozanovvv_
        self.solid, self.source = solid, text
        self.setCursor(Qt.PointingHandCursor)
        self.retitle()

    def retitle(self, source=None):
        text = tr(source or self.source)
        self.setText(text)
        self.setFixedSize(int(QFontMetricsF(font(14, QFont.DemiBold)).horizontalAdvance(text))
                          + 34, 36)

    # by lozanovvv_
    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        # by lozanovvv_
        p.setPen(QPen(QColor(SOCK), 2) if self.hasFocus() else Qt.NoPen)
        over = self.underMouse()
        p.setBrush(alpha(t["solid"], 0.82 if over else 1) if self.solid
                   else QColor(t["line"] if over else t["hover"]))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(font(14, QFont.DemiBold))
        p.setPen(QColor(t["on_solid"] if self.solid else t["ink"]))
        p.drawText(r, Qt.AlignCenter, self.text())


# by lozanovvv_
class Row(QAbstractButton):
    """Строка настроек: значение справа, переключатель или вариант с галочкой."""

    def __init__(self, parent, title, value="", switch=None, picked=None, warn=False):
        super().__init__(parent)
        title, value = tr(title), tr(value)
        self.title, self.value, self.switch = title, value, switch
        self.picked, self.warn = picked, warn
        self.setFixedSize(SHEET - 16, ROW)
        self.setCursor(Qt.PointingHandCursor)
        # by lozanovvv_
        state = value if switch is None else tr("включено" if switch else "выключено")
        if picked is not None:
            state = tr("выбрано") if picked else ""
        self.setAccessibleName(f"{title}: {state}" if state else title)

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    # by lozanovvv_
    def paintEvent(self, _):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(t["hover"]))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(0, 1, 0, -1), 11, 11)
        inner = QRectF(self.rect()).adjusted(12, 0, -12, 0)
        f = font(14, QFont.Medium)
        # by lozanovvv_
        fm = QFontMetricsF(f)
        p.setFont(f)
        p.setPen(QColor(t["ink"]))
        left = Qt.AlignVCenter | Qt.AlignLeft
        if self.switch is not None:
            p.drawText(inner, left, self.title)
            track = QRectF(inner.right() - 34, inner.center().y() - 10, 34, 20)
            on = QColor(SOCK if self.warn else t["solid"])
            p.setPen(Qt.NoPen)
            p.setBrush(on if self.switch else alpha(t["soft"], 0.42))
            # by lozanovvv_
            p.drawRoundedRect(track, 10, 10)
            knob = track.right() - 10 if self.switch else track.left() + 10
            p.setBrush(QColor("#13212c" if self.warn and self.switch else
                              t["on_solid"] if self.switch else t["face"]))
            p.drawEllipse(QPointF(knob, track.center().y()), 7, 7)
            return
        if self.picked is not None:
            p.drawText(inner, left, fm.elidedText(self.title, Qt.ElideRight, inner.width() - 26))
            if self.picked:
                p.setPen(QPen(QColor(t["ink"]), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                # by lozanovvv_
                x, y = inner.right() - 12, inner.center().y()
                p.drawPolyline(QPolygonF([QPointF(x, y), QPointF(x + 4, y + 4),
                                          QPointF(x + 11, y - 5)]))
            return
        p.drawText(inner, left, self.title)
        room = inner.width() - fm.horizontalAdvance(self.title) - 16
        p.setFont(font(14))
        p.setPen(QColor(t["soft"]))
        p.drawText(inner, Qt.AlignVCenter | Qt.AlignRight,
                   QFontMetricsF(font(14)).elidedText(self.value, Qt.ElideRight, room))
# by lozanovvv_


class Panel(QWidget):
    """Индикатор вверху экрана. В покое один иллюминатор; кнопки появляются под курсором,
    плашка с текстом только для подтверждения и ответа."""
    stop = Signal()
    mic = Signal()
    closed = Signal()
    answered = Signal(bool)
    talk = Signal(bool)             # кружок нажат и отпущен
    # by lozanovvv_
    quiet = Signal()                # щелчок по кружку обрывает голос агента
    changed = Signal(str, object)   # настройка изменена под стрелочкой
    sign_in = Signal()

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
                         | Qt.NoDropShadowWindowHint | Qt.WindowDoesNotAcceptFocus)
        load_fonts()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        # by lozanovvv_
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setWindowTitle("Downdraft")
        self.setFixedSize(OPEN + EDGE * 2, ROOM + EDGE * 2)
        self.sky = Sky()
        self.voice = 0.0            # громкость голоса агента
        self.state, self.level, self.wind, self.speed = "off", 0.0, 0.0, 0.0
        self.text = ""
        self.cfg, self.choices = {}, []
        self.sheet = None           # None | "main" | ключ раскрытой настройки
        self.note = ""              # пояснение внизу настроек
        # by lozanovvv_
        self.first = 0              # прокрутка длинного списка
        self.rows = []
        self.asking = self.busy = self.near = False
        self.listening = True
        self.by_button = False      # «Говорить по кнопке»
        self.free = False           # «Всё разрешать»
        self.w = self.h = float(DOT)
        self.goal = (self.w, self.h)
        self.reveal = 1.0
        self.last = time.monotonic()
        # by lozanovvv_
        self.shadow = None
        self._grab = None
        self._moved = False
        self._talking = False

        self.b_stop = Glyph(self, "stop", "Остановить", solid=True)
        self.b_mic = Glyph(self, "mic", "Выключить микрофон")
        self.b_close = Glyph(self, "open", "Настройки")
        self.hide_it, self.enter = Word(self, "Скрыть", False), Word(self, "Войти", False)
        self.yes, self.no = Word(self, "Да, выполнить", True), Word(self, "Нет", False)
        # by lozanovvv_
        self.b_stop.clicked.connect(self.stop)
        self.b_mic.clicked.connect(self.mic)
        self.b_close.clicked.connect(self._arrow)
        self.hide_it.clicked.connect(self.closed)
        self.enter.clicked.connect(self.sign_in)
        self.yes.clicked.connect(lambda: self.answered.emit(True))
        self.no.clicked.connect(lambda: self.answered.emit(False))

        self.grow = QVariantAnimation(self, duration=320, easingCurve=QEasingCurve.OutQuint)
        self.grow.setStartValue(0.0)
        # by lozanovvv_
        self.grow.setEndValue(1.0)
        self.grow.valueChanged.connect(self._grown)
        self.ink = QVariantAnimation(self, duration=240, easingCurve=QEasingCurve.OutCubic)
        self.ink.setStartValue(0.0)
        self.ink.setEndValue(1.0)
        self.ink.valueChanged.connect(self._inked)
        self.clock = QTimer(self, interval=16, timeout=self._tick)
        self.calm = QTimer(self, singleShot=True, timeout=self._calm)
        self.away = QTimer(self, singleShot=True, interval=450, timeout=self._left)
        self.fold = QTimer(self, singleShot=True, interval=12_000, timeout=self.close_sheet)
        # by lozanovvv_
        QApplication.styleHints().colorSchemeChanged.connect(lambda _: self._retint())
        self.refresh()

    # --- раскладка ---
    @property
    def opened(self):
        return bool(self.text) and not self.sheet

    def _buttons(self):
        out = [self.b_stop] if self.busy and not self.asking else []
        # by lozanovvv_
        if not self.opened:
            if not self.by_button and (self.near or not self.listening):
                out.append(self.b_mic)
            if self.near or self.sheet:
                out.append(self.b_close)
        return out

    def _side(self):
        """Место справа под кнопку «Стоп»."""
        return 38 if self.busy and not self.asking else 0
    # by lozanovvv_

    def _text_box(self):
        width = OPEN - 52 - 18 - self._side()
        return QFontMetricsF(font(15, QFont.Medium)).boundingRect(
            QRectF(0, 0, width, 1000), Qt.TextWordWrap, self.text)

    # --- настройки под стрелочкой ---
    def settings(self, cfg, mics):
        self.cfg, self.choices = cfg, choices(mics)

    # by lozanovvv_
    def set_models(self, names):
        self.choices = [(k, t, named(names) if k == "mode" else o) for k, t, o in self.choices]
        if self.sheet:
            self.fill()

    def _arrow(self):
        if self.sheet == "main":
            self.close_sheet()
        else:
            self._open_sheet(self.sheet[:-1] if (self.sheet or "").endswith("+") else
                             # by lozanovvv_
                             "more" if self.sheet in MORE else "main")

    def _open_sheet(self, page):
        self.sheet, self.first = page, 0
        self.calm.stop()
        self.text = ""
        if page != "main":
            self.note = ""
        self.fill()

    # by lozanovvv_
    def close_sheet(self):
        self.fold.stop()
        self.sheet, self.note = None, ""
        self.fill()

    def retitle(self):
        """Язык программы сменился."""
        for b in (self.yes, self.no, self.hide_it, self.enter):
            b.retitle("No" if b is self.no and tr("Нет") != "Нет" else None)
        self.b_stop.set_kind("stop", "Остановить")
        # by lozanovvv_
        self.set_mic(self.listening)

    def _pick(self, key, value):
        self.note = ""
        self.sheet, self.first = "more" if key in MORE else "main", 0
        self.changed.emit(key, value)
        self.fill()

    def fill(self):
        """Строки собираются заново из настроек, поэтому всегда показывают правду."""
        # by lozanovvv_
        for row in self.rows:
            row.hide()
            row.deleteLater()
        self.rows = []
        if self.sheet in ("main", "more"):
            for key, title, options in self.choices:
                if (key in MORE) != (self.sheet == "more") \
                        or key == "talk_key" and self.cfg["talk"] != "button" \
                        or key.endswith("_access") and key != self.cfg["engine"] + "_access":
                    continue
                # by lozanovvv_
                if key == "backup":
                    spare = [n for n in self.cfg[key] if n != self.cfg["engine"]]
                    value = ", ".join(dict(options)[n].split(",")[0].split(" (")[0]
                                      for n in spare) or "Нет"
                else:
                    value = dict(options).get(self.cfg[key], "Не найден")
                row = Row(self, title, value)
                row.clicked.connect(lambda _=False, k=key: self._open_sheet(k))
                self.rows.append(row)
            for key, title in SWITCHES:
                # by lozanovvv_
                if (key in MORE) != (self.sheet == "more"):
                    continue
                on = self.cfg[key]
                row = Row(self, title, switch=on, warn=key == "allow_all")
                row.clicked.connect(lambda _=False, k=key, v=not on: self._pick(k, v))
                self.rows.append(row)
            if self.sheet == "main":
                row = Row(self, "Ещё", "Язык, микрофон, запуск")
                row.clicked.connect(lambda: self._open_sheet("more"))
                self.rows.append(row)
        # by lozanovvv_
        elif self.sheet:
            key = self.sheet.rstrip("+")
            options = next(o for k, _, o in self.choices if k == key)
            if key in ("engine", "backup"):
                self._brains(key, options)
            else:
                self.first = max(0, min(self.first, len(options) - FIT))
                for value, title in options[self.first:self.first + FIT]:
                    row = Row(self, title, picked=self.cfg[key] == value)
                    row.clicked.connect(lambda _=False, k=key, v=value: self._pick(k, v))
                    # by lozanovvv_
                    self.rows.append(row)
        inside = self.sheet not in (None, "main")
        self.b_close.set_kind(*(("back", "Назад") if inside else ("close", "Свернуть настройки")
                                if self.sheet else ("open", "Настройки")))
        self.refresh()

    def _brains(self, key, options):
        """Три главных ИИ, остальные на следующей странице. Запасных можно выбрать несколько."""
        deep, spare = self.sheet.endswith("+"), self.cfg["backup"]
        for value, title in options:
            # by lozanovvv_
            if (value in BIG) == deep or key == "backup" and value == self.cfg["engine"]:
                continue
            if key == "engine":
                row = Row(self, title, picked=self.cfg["engine"] == value)
                row.clicked.connect(lambda _=False, v=value: self._pick("engine", v))
            else:
                on = value in spare
                row = Row(self, f"{spare.index(value) + 1}. {tr(title)}" if on else title,
                          switch=on)
                row.clicked.connect(lambda _=False, v=value: self.changed.emit("backup", v))
            # by lozanovvv_
            self.rows.append(row)
        if not deep:
            chosen = [self.cfg["engine"]] if key == "engine" else \
                [n for n in spare if n != self.cfg["engine"]]
            names = [dict(options)[n].split(",")[0] for n in chosen if n not in BIG]
            row = Row(self, "Другие", ", ".join(names) or "DeepSeek, Grok, Qwen…")
            row.clicked.connect(lambda: self._open_sheet(key + "+"))
            self.rows.append(row)

    def _note_box(self):
        # by lozanovvv_
        return QFontMetricsF(font(12)).boundingRect(
            QRectF(0, 0, SHEET - 40, 200), Qt.TextWordWrap, self.note)

    def _sheet_high(self):
        high = DOT + ROW * len(self.rows) + 10
        if self.note:
            high += self._note_box().height() + 12
        return high + (48 if self.sheet == "main" else 0)

    def wheelEvent(self, e):
        # by lozanovvv_
        if self.sheet not in (None, "main", "more"):
            self.first += -1 if e.angleDelta().y() > 0 else 1
            self.fill()

    def refresh(self):
        if self.sheet:
            goal = (float(SHEET), min(float(ROOM), float(self._sheet_high())))
        elif self.opened:
            box = self._text_box()
            wide = OPEN if self.asking else min(OPEN, box.width() + 76 + self._side())
            # by lozanovvv_
            goal = (float(wide), min(float(ROOM), max(DOT, box.height() + 24)
                                     + (50 if self.asking else 0)))
        else:
            n = len(self._buttons())
            goal = (float(DOT + n * 36 + (4 if n else 0)), float(DOT))
        if goal != self.goal:
            self.start = (self.w, self.h)
            self.goal = goal
            self.grow.stop()
            self.grow.start()
        # by lozanovvv_
        self._arrange()
        self.update()

    def _grown(self, t):
        self.w = self.start[0] + (self.goal[0] - self.start[0]) * t
        self.h = self.start[1] + (self.goal[1] - self.start[1]) * t
        self.shadow = None
        self._arrange()
        self.update()

    # by lozanovvv_
    def _inked(self, v):
        self.reveal = float(v)
        self.update()

    def capsule(self):
        return QRectF(EDGE + (OPEN - self.w) / 2, EDGE, self.w, self.h)

    def _arrange(self):
        """Кнопка видна, только когда капсула уже выросла до неё."""
        cap, shown = self.capsule(), self._buttons()
        # by lozanovvv_
        x = cap.right() - 5 - 36 * len(shown)
        for b in (self.b_stop, self.b_mic, self.b_close):
            if b in shown:
                b.move(round(x), int(cap.top()) + 5)
                b.setVisible(x >= cap.left() + DOT - 8)
                x += 36
            else:
                b.hide()
        for i, row in enumerate(self.rows):
            y = int(cap.top()) + DOT + i * ROW
            # by lozanovvv_
            row.move(round(cap.left()) + 8, y)
            row.setVisible(self.w > SHEET - 6 and y + ROW <= cap.bottom() - 4)
        foot = self.sheet == "main" and self.h > self.goal[1] - 6 and self.w > SHEET - 6
        y = round(cap.top() + self.goal[1]) - 46
        self.hide_it.move(round(cap.left()) + 12, y)
        self.enter.move(round(cap.left()) + 20 + self.hide_it.width(), y)
        self.hide_it.setVisible(foot)
        self.enter.setVisible(foot)
        ready = self.asking and self.h > self.goal[1] - 12
        self.yes.setVisible(ready)
        # by lozanovvv_
        self.no.setVisible(ready)
        y = int(EDGE + self.goal[1]) - 52
        self.yes.move(EDGE + 50, y)
        self.no.move(EDGE + 50 + self.yes.width() + 8, y)

    def _retint(self):
        self.shadow = None
        self.update()

    # --- движение ---
    # by lozanovvv_
    def set_state(self, state):
        self.state = state
        self.update()

    def showEvent(self, e):
        self.last = time.monotonic()
        self.clock.start()

    def hideEvent(self, e):
        self.clock.stop()
        # by lozanovvv_
        eyes.own.pop("panel", None)
        if self.sheet:
            self.close_sheet()

    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        loud = max(self.voice, self.level if self.listening and self.state != "load" else 0.0)
        self.wind += (loud - self.wind) * min(1, dt * (16 if loud > self.wind else 5))
        # by lozanovvv_
        goal = {"work": 1.0, "load": 0.22}.get(self.state, 0.0)
        self.speed += (goal - self.speed) * min(1, dt * 2.6)
        self.sky.fall += dt * self.speed
        self.sky.drift += dt * (0.7 + 5 * self.wind)
        if MAC:                     # прозрачные места пропускают щелчки
            at = self.mapFromGlobal(QCursor.pos())
            eyes.win.let_through(self.winId(), not self.capsule().contains(QPointF(at)))
        eyes.own["panel"] = physical(self, self.capsule().adjusted(-26, -14, 26, 30))
        self.update(int(self.capsule().left()) - 12, EDGE - 12, DOT + 24, DOT + 24)

    # by lozanovvv_
    # --- рисование ---
    def _shadow(self):
        """Мягкая тень поднимает индикатор над окнами."""
        if self.shadow is None:
            k = 4
            img = QImage(self.width() // k, self.height() // k, QImage.Format_ARGB32_Premultiplied)
            img.fill(0)
            p = QPainter(img)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            # by lozanovvv_
            p.scale(1 / k, 1 / k)
            base = self.capsule()
            steps, strength = 13, theme()["shade"]
            for i in range(steps):
                spread = 20 * (1 - i / steps)
                p.setBrush(QColor(12, 28, 40, round(strength / steps * (0.35 + 0.9 * i / steps))))
                r = base.adjusted(-spread + 4, -spread + 8, spread - 4, spread + 5)
                p.drawRoundedRect(r, DOT / 2 + spread * 0.7, DOT / 2 + spread * 0.7)
            p.end()
            self.shadow = img
        # by lozanovvv_
        return self.shadow

    def paintEvent(self, _):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(QRectF(self.rect()), self._shadow())
        cap, r = self.capsule(), DOT / 2
        p.setPen(QPen(alpha("#0c1c28", 0.10 if t is LIGHT else 0.5), 1))
        # by lozanovvv_
        p.setBrush(QColor(t["face"]))
        p.drawRoundedRect(cap.adjusted(-0.5, -0.5, 0.5, 0.5), r + 0.5, r + 0.5)
        p.setPen(QPen(QColor(t["edge"]), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(cap.adjusted(0.5, 0.5, -0.5, -0.5), r - 0.5, r - 0.5)
        self._window(p, QPointF(cap.left() + r, cap.top() + r))
        if not self.opened and not self.sheet:
            return
        clip = QPainterPath()
        clip.addRoundedRect(cap, r, r)
        # by lozanovvv_
        p.setClipPath(clip)
        if self.sheet:
            title = next((name for k, name, _ in self.choices if k == self.sheet),
                         "Ещё" if self.sheet == "more" else
                         "Другие ИИ" if self.sheet.endswith("+") else "Настройки")
            title = tr(title)
            p.setFont(font(15, QFont.DemiBold))
            p.setPen(QColor(t["ink"]))
            p.drawText(QRectF(cap.left() + 50, cap.top(), 170, DOT),
                       Qt.AlignVCenter | Qt.AlignLeft, title)
            # by lozanovvv_
            if self.note:
                p.setFont(font(12))
                p.setPen(QColor(t["soft"]))
                p.drawText(QRectF(cap.left() + 20, cap.top() + DOT + ROW * len(self.rows) + 6,
                                  SHEET - 40, 200), Qt.TextWordWrap, self.note)
            if self.sheet == "main":
                p.setFont(font(9, QFont.Medium))
                p.setPen(alpha(t["soft"], 0.42))
                p.drawText(QRectF(cap.left(), EDGE + self.goal[1] - 20, self.w - 18, 12),
                           Qt.AlignRight, "by lozanovvv_")
            # by lozanovvv_
            return
        box = self._text_box()
        top = EDGE + max(12.0, (DOT - box.height()) / 2) + (1 - self.reveal) * 5
        p.setFont(font(15, QFont.Medium))
        p.setPen(alpha(t["ink"], self.reveal))
        p.drawText(QRectF(cap.left() + 52, top, box.width() + 4, box.height() + 2),
                   Qt.TextWordWrap, self.text)
        if self.asking:
            p.setFont(font(9, QFont.Medium))
            p.setPen(alpha(t["soft"], 0.42 * self.reveal))
            # by lozanovvv_
            p.drawText(QRectF(EDGE, EDGE + self.goal[1] - 18, OPEN - 20, 12), Qt.AlignRight,
                       "by lozanovvv_")

    def _window(self, p, c):
        """Иллюминатор и ветер вокруг него."""
        r = 14.5
        t = time.monotonic()
        if self.wind > 0.01 or self.speed > 0.02:
            for layer, (col, a) in enumerate((("#ff9f6b", 0.38), ("#5aa6c6", 0.34))):
                path = QPainterPath()
                # by lozanovvv_
                reach = 1.5 + self.wind * (7 - layer * 2) + self.speed * 2.6
                for i in range(73):
                    q = i / 72 * math.tau
                    n = (math.sin(q * 3 + t * (3.1 + layer)) + math.sin(q * 2 - t * 2.3 + layer * 2)
                         + 0.6 * math.sin(q * 5 + t * 4.7)) / 2.6
                    d = r + reach * (0.55 + 0.45 * n)
                    pt = QPointF(c.x() + math.cos(q) * d, c.y() + math.sin(q) * d)
                    path.moveTo(pt) if i == 0 else path.lineTo(pt)
                p.setPen(Qt.NoPen)
                p.setBrush(alpha(col, a))
                # by lozanovvv_
                p.drawPath(path)
        self.sky.paint(p, c, r, dim=0.0 if self.listening or self.busy else
                       0.22 if self.by_button else 0.5)
        if self.free:                   # постоянное напоминание: вопросов не будет
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(SOCK), 2.4))
            p.drawEllipse(c, r + 2.6, r + 2.6)

    # --- поведение ---
    def set_mic(self, on):
        # by lozanovvv_
        self.listening = on
        self.b_mic.set_kind("mic" if on else "mute",
                            "Выключить микрофон" if on else "Включить микрофон")
        self.refresh()

    def set_busy(self, on):
        if on != self.busy:
            self.busy = on
            self.refresh()

    # by lozanovvv_
    def ask(self, question):
        """Подтверждение: вопрос и две кнопки, пока человек не ответит."""
        self.asking = True
        self.close_sheet()
        self.calm.stop()
        self._write(question)

    def end_ask(self):
        self.asking = False
        self._calm()
    # by lozanovvv_

    def say(self, text, about_settings=False):
        """Ответ. Держится столько, сколько нужно на чтение."""
        if about_settings and self.sheet:       # пояснение не закрывает настройки
            self.note = tr(text)[:200]
            self.fill()
            return
        if not self.asking:
            if self.sheet:
                self.close_sheet()
            # by lozanovvv_
            self._write(text)
            self.calm.start(int(2600 + 55 * len(self.text)))

    def _write(self, text):
        old, text = self.text, tr(text)
        self.text = text[:420] + ("…" if len(text) > 420 else "")
        if not old or not self.text.startswith(old):
            self.ink.stop()
            self.ink.start()
        self.refresh()
    # by lozanovvv_

    def _calm(self):
        if self.asking or self.near and self.text:
            self.calm.start(1200)
            return
        self.text = ""
        self.refresh()

    def enterEvent(self, e):
        self.away.stop()
        # by lozanovvv_
        self.fold.stop()
        if not self.near:
            self.near = True
            self.refresh()

    def leaveEvent(self, e):
        self.away.start()

    def _left(self):
        self.near = False
        # by lozanovvv_
        if self.sheet:
            self.fold.start()
        self.refresh()

    def _on_orb(self, at):
        c = self.capsule()
        return math.hypot(at.x() - c.left() - DOT / 2, at.y() - c.top() - DOT / 2) < DOT / 2

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            # by lozanovvv_
            return
        if self._on_orb(e.position()):
            self.quiet.emit()
        if self.by_button and not self.asking and self._on_orb(e.position()):
            self._talking = True
            self.talk.emit(True)
        elif self.capsule().contains(e.position()):
            self._grab = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        # by lozanovvv_
        if e.buttons() & Qt.LeftButton and self._grab is not None:
            self.move(e.globalPosition().toPoint() - self._grab)
            self._moved = True

    def mouseReleaseEvent(self, e):
        self._grab = None
        if self._talking:
            self._talking = False
            self.talk.emit(False)

    # by lozanovvv_
    def appear(self):
        if not self._moved:
            screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
            r = screen.availableGeometry()
            self.move(r.center().x() - self.width() // 2, r.top() - EDGE + 10)
        self.show()
        self.raise_()
        if MAC:
            eyes.win.float_window(self.winId())
            on_stream(self, getattr(self, "shown_on_stream", True))
# by lozanovvv_


class Overlay(QWidget):
    """Прозрачный слой: пропускает щелчки, рисует курсор агента и пометки на экране."""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
                         | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        # by lozanovvv_
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setWindowTitle("Downdraft overlay")
        self.trail, self.rings, self.marks = [], [], []
        self.tip = None
        self.seen = 0.0
        self.dirty = QRectF()
        self.clock = QTimer(self, interval=16, timeout=self._tick)
        self.fade = QTimer(self, singleShot=True, interval=9000, timeout=self._unmark)

    # by lozanovvv_
    @staticmethod
    def _screen(x, y):
        """Экран и коэффициент: система считает в пикселях, Qt в масштабированных точках."""
        for s in QApplication.screens():
            g, k = s.geometry(), ratio(s)
            if g.x() <= x < g.x() + g.width() * k and g.y() <= y < g.y() + g.height() * k:
                return s
        return QApplication.primaryScreen()

    def _place(self, x, y):
        # by lozanovvv_
        s = self._screen(x, y)
        if self.geometry() != s.geometry():
            self.setGeometry(s.geometry())
            self.trail.clear()
        if not self.isVisible():
            self.show()
            if MAC:
                eyes.win.float_window(self.winId())
                on_stream(self, getattr(self, "shown_on_stream", True))
        self.clock.start()
        # by lozanovvv_
        return s.geometry(), ratio(s)

    def cursor_at(self, x, y):
        g, k = self._place(x, y)
        self.tip = QPointF((x - g.x()) / k, (y - g.y()) / k)
        self.seen = time.monotonic()
        self.trail.append((self.tip, self.seen))

    def click_at(self, x, y):
        self.cursor_at(x, y)
        # by lozanovvv_
        self.rings.append((self.tip, self.seen))

    def show_marks(self, marks):
        self.marks = []
        for i, ((left, top, right, bottom), label) in enumerate(marks):
            g, k = self._place((left + right) // 2, (top + bottom) // 2)
            rect = QRectF((left - g.x()) / k, (top - g.y()) / k,
                          (right - left) / k, (bottom - top) / k)
            self.marks.append((rect, label, time.monotonic() + i * 0.22, self._loop(rect, i)))
        self.fade.start()
    # by lozanovvv_

    @staticmethod
    def _loop(rect, seed):
        """Обводка от руки: концы заходят друг за друга, линия чуть гуляет."""
        rng = random.Random(seed + int(rect.x()))
        c = rect.center()
        a, b = rect.width() / 2 + 14, rect.height() / 2 + 12
        power = 2.6                         # между овалом и скруглённой рамкой
        pts, start = [], -2.3 + rng.uniform(-0.2, 0.2)
        w1, w2 = rng.uniform(0, 6), rng.uniform(0, 6)
        # by lozanovvv_
        for i in range(101):
            u = i / 100
            q = start + u * (math.tau + 0.42)
            cs, sn = math.cos(q), math.sin(q)
            swell = 1 + 0.022 * math.sin(q * 2 + w1) + 0.07 * (u - 0.5) * math.sin(q + w2)
            pts.append(QPointF(
                c.x() + math.copysign(abs(cs) ** (2 / power), cs) * a * swell,
                c.y() + math.copysign(abs(sn) ** (2 / power), sn) * (b * swell + 5 * (u - 0.5))))
        return pts

    # by lozanovvv_
    def _tick(self):
        now = time.monotonic()
        self.trail = [x for x in self.trail if now - x[1] < 0.42]
        self.rings = [x for x in self.rings if now - x[1] < 0.55]
        if self.tip is not None and now - self.seen > 1.6:
            self.tip = None
        if self.tip is None and not self.marks and not self.rings:
            self.clock.stop()
            self.hide()
        # перерисовываем только занятое место: на 4K весь экран 60 раз в секунду дорог
        # by lozanovvv_
        area = QRectF()
        for at, _ in (*self.trail, *self.rings, *([(self.tip, 0)] if self.tip else [])):
            area |= QRectF(at.x() - 48, at.y() - 48, 112, 112)
        for rect, *_ in self.marks:
            area |= rect.adjusted(-190, -170, 190, 170)
        self.update((area | self.dirty).toAlignedRect())
        self.dirty = area
        if area.isEmpty():
            eyes.own.pop("overlay", None)
        else:
            # by lozanovvv_
            eyes.own["overlay"] = physical(self, area)

    def _unmark(self):
        self.marks = []

    def clear(self):
        eyes.own.pop("overlay", None)
        self.trail, self.rings, self.marks, self.tip = [], [], [], None
        self.clock.stop()
        self.update()
        # by lozanovvv_
        self.hide()

    def paintEvent(self, _):
        now = time.monotonic()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for (at, born) in self.rings:
            u = (now - born) / 0.55
            ease = 1 - (1 - u) ** 3
            p.setBrush(alpha(SOCK, 0.34 * (1 - u)))
            # by lozanovvv_
            p.setPen(QPen(alpha("#ffffff", 0.95 * (1 - u)), 2.2 * (1 - u) + 0.4))
            p.drawEllipse(at, 5 + 25 * ease, 5 + 25 * ease)
        self._paint_trail(p, now)
        for mark in self.marks:
            self._paint_mark(p, now, *mark)
        if self.tip is not None:
            left = 1.6 - (now - self.seen)
            p.save()
            p.setOpacity(max(0.0, min(1.0, left / 0.35)))
            p.translate(self.tip)
            # by lozanovvv_
            for i in range(5):              # мягкая тень курсора
                p.setPen(QPen(QColor(10, 25, 38, 13), 3 + i * 2.6, Qt.SolidLine, Qt.RoundCap,
                              Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(pointer(27).translated(1, 3))
            shape = pointer(27)
            air = QLinearGradient(0, 0, 18, 27)
            air.setColorAt(0, QColor("#ffc98f"))
            air.setColorAt(0.45, QColor("#e58f82"))
            air.setColorAt(1, QColor("#2f6483"))
            # by lozanovvv_
            p.setBrush(air)
            p.setPen(QPen(QColor("#ffffff"), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(shape)
            p.restore()

    def _paint_trail(self, p, now):
        """Три нити воздуха расходятся за курсором."""
        if len(self.trail) < 3:
            return
        off = QPointF(9, 11)                # из середины тела курсора
        # by lozanovvv_
        for lane, col in ((-1, "#ffc98f"), (0, "#ffffff"), (1, "#7fb0c8")):
            for (a, ta), (b, tb) in zip(self.trail, self.trail[1:]):
                d = b - a
                length = math.hypot(d.x(), d.y())
                if length < 0.4:
                    continue
                n = QPointF(-d.y() / length, d.x() / length) * lane
                ua, ub = (min(1.0, max(0.0, (now - t) / 0.42)) for t in (ta, tb))
                p.setPen(QPen(alpha(col, 0.62 * (1 - ub) ** 1.6), 3.2 * (1 - ub) + 0.3,
                              Qt.SolidLine, Qt.RoundCap))
                # by lozanovvv_
                p.drawLine(a + off + n * (2.5 + 10 * ua), b + off + n * (2.5 + 10 * ub))

    def _paint_mark(self, p, now, rect, label, born, pts):
        u = min(1.0, max(0.0, (now - born) / 0.55))
        if u <= 0:
            return
        ease = 1 - (1 - u) ** 3
        line = QPolygonF(pts[:max(2, round(len(pts) * ease))])
        for color, w in ((QColor(19, 33, 44, 70), 8.5), (QColor("#ffffff"), 6.4),
                         (QColor(SOCK), 3.8)):
            # by lozanovvv_
            p.setPen(QPen(color, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(line)
        show = min(1.0, max(0.0, (now - born - 0.3) / 0.25))
        if show <= 0 or not label:
            return
        f = font(15, QFont.DemiBold)
        fm = QFontMetricsF(f)
        inner = fm.boundingRect(QRectF(0, 0, 280, 400), Qt.TextWordWrap, label)
        w, h = inner.width() + 32, inner.height() + 20
        # by lozanovvv_
        x = min(max(10.0, rect.center().x() - w / 2), self.width() - w - 10)
        y = rect.top() - 28 - h
        if y < 10:
            y = rect.bottom() + 28
        y += (1 - show) * 6
        box = QRectF(x, y, w, h)
        round_ = min(20.0, h / 2)
        p.save()
        p.setOpacity(show)
        p.setPen(Qt.NoPen)
        # by lozanovvv_
        for i in range(6):
            p.setBrush(QColor(10, 25, 38, 12))
            p.drawRoundedRect(box.adjusted(-i * 2, -i * 2 + 4, i * 2, i * 2 + 4),
                              round_ + i * 2, round_ + i * 2)
        p.setBrush(QColor("#13212c"))
        p.drawRoundedRect(box, round_, round_)
        p.setFont(f)
        p.setPen(QColor("#ffffff"))
        p.drawText(box.adjusted(16, 10, -14, -8), Qt.TextWordWrap | Qt.AlignHCenter, label)
        p.restore()
# by lozanovvv_


class Tray(QSystemTrayIcon):
    changed = Signal(str, object)
    open_panel = Signal()
    write = Signal()
    show_log = Signal()
    sign_in = Signal()
    leave = Signal()

    # by lozanovvv_
    def __init__(self, cfg, mics):
        super().__init__(icon())
        self.cfg = cfg
        self.setToolTip("Downdraft by lozanovvv_")
        self.menu = QMenu()
        dress_menu(self.menu)
        self.titles = []            # (пункт, русский текст)
        self._item("Показать", self.open_panel.emit)
        self._item("Напечатать команду…", self.write.emit)
        self.menu.addSeparator()
        # by lozanovvv_
        self.names = {}
        self.marks = []             # (ключ, значение, пункт меню)
        for key, title, options in choices(mics):
            if key.endswith("_access"):
                title = "Claude, подключение" if key[0:2] == "cl" else "Codex, подключение"
            self._choice(title, key, options)
        for key, title in SWITCHES:
            a = QAction(tr(title), self.menu, checkable=True)
            self.titles.append((a, title))
            a.triggered.connect(lambda on, k=key: self.changed.emit(k, on))
            # by lozanovvv_
            self.menu.addAction(a)
            self.marks.append((key, True, a))
        self.sync()
        self.menu.addSeparator()
        self._item("Войти в аккаунт", self.sign_in.emit)
        self._item("Открыть журнал", self.show_log.emit)
        self._item("Выход", self.leave.emit)
        self.setContextMenu(self.menu)
        self.activated.connect(
            lambda why: why == QSystemTrayIcon.Trigger and self.open_panel.emit())
    # by lozanovvv_

    def _item(self, title, then):
        self.titles.append((self.menu.addAction(tr(title), then), title))

    def _choice(self, title, key, options):
        sub = self.menu.addMenu(tr(title))
        self.titles.append((sub.menuAction(), title))
        dress_menu(sub)
        group = QActionGroup(sub)
        group.setExclusive(key != "backup")
        # by lozanovvv_
        rest = None
        for value, label in options:
            if key in ("engine", "backup") and value not in BIG and rest is None:
                rest = sub.addMenu(tr("Другие"))
                self.titles.append((rest.menuAction(), "Другие"))
                dress_menu(rest)
            a = QAction(tr(label), sub, checkable=True)
            self.titles.append((a, label))
            a.triggered.connect(lambda _=False, v=value: self.changed.emit(key, v))
            group.addAction(a)
            # by lozanovvv_
            (rest or sub).addAction(a)
            self.marks.append((key, value, a))

    def set_models(self, names):
        self.names, labels = names, dict(named(names))
        for key, value, action in self.marks:
            if key == "mode":
                action.setText(tr(labels[value]))

    def retitle(self):
        # by lozanovvv_
        for item, source in self.titles:
            item.setText(tr(source))
        self.set_models(self.names)

    def sync(self):
        """Галочки повторяют настройки, где бы их ни поменяли."""
        for key, value, action in self.marks:
            now = self.cfg[key]
            action.setChecked(value in now if isinstance(now, list) else now == value)

# by lozanovvv_

def on_stream(widget, visible):
    widget.shown_on_stream = visible
    if sys.platform in ("win32", "darwin"):
        from . import win
        win.show_in_capture(widget.winId(), visible)


def physical(widget, area):
    """Прямоугольник виджета в пикселях экрана."""
    # by lozanovvv_
    at = widget.mapToGlobal(area.center().toPoint())
    s = QApplication.screenAt(at) or widget.screen()
    g, k = s.geometry(), ratio(s)
    p = widget.pos()
    return tuple(o + (v + q - o) * k for o, v, q in (
        (g.x(), area.left(), p.x()), (g.y(), area.top(), p.y()),
        (g.x(), area.right(), p.x()), (g.y(), area.bottom(), p.y())))
