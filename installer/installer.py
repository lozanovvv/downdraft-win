"""Установщик Downdraft: окно в стиле самой программы."""
import ctypes
import locale
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

# by lozanovvv_
from PySide6.QtCore import (QEasingCurve, QObject, QPointF, QRect, QRectF, Qt, QTimer,
                            QVariantAnimation, Signal)
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QIcon, QImage,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
                           QRadialGradient)
from PySide6.QtWidgets import QAbstractButton, QApplication, QFileDialog, QWidget

import work
from texts import MAC, T

# by lozanovvv_
W, H, ART = 800, 540, 280
LIGHT = {"face": "#fdfdfc", "ink": "#13212c", "soft": "#647480", "hover": "#edf0f1",
         "line": "#dfe5e8", "solid": "#13212c", "on": "#ffffff"}
DARK = {"face": "#17222b", "ink": "#f1f5f6", "soft": "#93a5b1", "hover": "#24323d",
        "line": "#2f404d", "solid": "#f1f5f6", "on": "#13212c"}
SUN = "#ff9f6b"
family = "Segoe UI"
moves = True        # False, если в системе выключены анимации


# by lozanovvv_
def theme():
    dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    return DARK if dark else LIGHT


def font(px, weight=QFont.Normal):
    f = QFont(family)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setHintingPreference(QFont.PreferNoHinting)
    # by lozanovvv_
    return f


def mix(color, a):
    c = QColor(color)
    c.setAlphaF(a)
    return c


def blend(a, b, k):
    # by lozanovvv_
    """Цвет между двумя, k от 0 до 1."""
    a, b = QColor(a), QColor(b)
    return QColor.fromRgbF(*(x + (y - x) * k for x, y in zip(a.getRgbF(), b.getRgbF())))


def calm(k):
    """Быстрое начало и мягкая остановка."""
    return 1 - (1 - max(0.0, min(1.0, k))) ** 3


# by lozanovvv_
def system_moves():
    """Просит ли человек в настройках системы не показывать анимации."""
    try:
        if sys.platform == "win32":
            on = ctypes.c_int(1)
            ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
            return bool(on.value)
        if MAC:
            got = subprocess.run(["defaults", "read", "com.apple.universalaccess", "reduceMotion"],
                                 capture_output=True, text=True, timeout=2)
            # by lozanovvv_
            return got.stdout.strip() != "1"
    except (OSError, AttributeError, subprocess.SubprocessError):
        pass
    return True


class Glide:
    """Число, которое плавно идёт к новому значению и перерисовывает свой виджет."""

    def __init__(self, widget, value, ms=180):
        # by lozanovvv_
        self.now, self.to, self.widget = float(value), float(value), widget
        self.run = QVariantAnimation(widget, duration=ms, easingCurve=QEasingCurve.OutCubic)
        self.run.valueChanged.connect(self._put)

    def _put(self, v):
        self.now = v
        self.widget.update()

    def aim(self, to):
        if to == self.to:
            # by lozanovvv_
            return
        self.to = float(to)
        self.run.stop()
        if not moves:
            self._put(self.to)
            return
        self.run.setStartValue(self.now)
        self.run.setEndValue(self.to)
        self.run.start()

# by lozanovvv_

OLD_VOICES = {"dmitri": "aidar", "denis": "aidar", "ruslan": "eugene", "irina": "kseniya"}
OTHERS = [("deepseek", "DeepSeek"), ("grok", "Grok"), ("qwen", "Qwen"), ("kimi", "Kimi"),
          ("glm", "GLM"), ("mistral", "Mistral"), ("openrouter", "OpenRouter"),
          ("ollama", "Ollama")]


class Pill(QAbstractButton):
    """Кнопка внизу окна."""

    # by lozanovvv_
    def __init__(self, parent, solid=False):
        super().__init__(parent)
        self.solid = solid
        self.over = Glide(self, 0, 140)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def put(self, text):
        self.setText(text)
        self.setAccessibleName(text)
        # by lozanovvv_
        self.setFixedSize(int(QFontMetricsF(font(15, QFont.DemiBold)).horizontalAdvance(text))
                          + 44, 42)

    def enterEvent(self, e):
        self.over.aim(1)

    def leaveEvent(self, e):
        self.over.aim(0)

    def paintEvent(self, _):
        # by lozanovvv_
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        p.setPen(QPen(QColor(SUN), 2) if self.hasFocus() else Qt.NoPen)
        over = self.over.now
        p.setBrush(mix(t["solid"], 1 - 0.15 * over) if self.solid
                   else blend(t["hover"], t["line"], over))
        if self.isDown():
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(0.97, 0.97)
            # by lozanovvv_
            p.translate(-self.width() / 2, -self.height() / 2)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(font(15, QFont.DemiBold))
        p.setPen(QColor(t["on"] if self.solid else t["ink"]))
        p.drawText(r, Qt.AlignCenter, self.text())


class Card(QAbstractButton):
    """Большой вариант с пояснением."""

    # by lozanovvv_
    @staticmethod
    def tick(p, c, size, k, color, wide):
        """Галочка, нарисованная до доли k."""
        if k <= 0:
            return
        a, b, d = (c + QPointF(x, y) * size for x, y in ((-4, 0), (-1, 3), (4, -3)))
        line = [a, a + (b - a) * min(1, k / 0.35)]
        if k > 0.35:
            line.append(b + (d - b) * min(1, (k - 0.35) / 0.65))
        p.setBrush(Qt.NoBrush)
        # by lozanovvv_
        p.setPen(QPen(QColor(color), wide, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(QPolygonF(line))

    def __init__(self, parent, title, about, on, was=None):
        super().__init__(parent)
        self.title, self.about, self.on = title, about, on
        self.over, self.level = Glide(self, 0, 140), Glide(self, on if was is None else was, 220)
        self.level.aim(on)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        # by lozanovvv_
        self.setAccessibleName(f"{title}. {about}")

    def enterEvent(self, e):
        self.over.aim(1)

    def leaveEvent(self, e):
        self.over.aim(0)

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        # by lozanovvv_
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        k = self.level.now
        p.setBrush(mix(t["hover"], max(k, self.over.now)))
        p.setPen(QPen(blend(t["line"], SUN, 1 if self.hasFocus() else k), 1.2 + 0.8 * k))
        p.drawRoundedRect(r, 16, 16)
        c = QPointF(r.right() - 26, r.center().y())
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(t["line"]), 1.6))
        p.drawEllipse(c, 9, 9)
        # by lozanovvv_
        p.setBrush(QColor(SUN))
        p.setPen(Qt.NoPen)
        p.drawEllipse(c, 9.8 * k, 9.8 * k)
        self.tick(p, c, 1, k * 1.6 - 0.6, "#13212c", 2)
        p.setPen(QColor(t["ink"]))
        p.setFont(font(16, QFont.DemiBold))
        room = r.width() - 76
        box = QFontMetricsF(font(13)).boundingRect(QRectF(0, 0, room, 100), Qt.TextWordWrap,
                                                   self.about)
        y = r.center().y() - (24 + box.height()) / 2
        # by lozanovvv_
        p.drawText(QRectF(r.left() + 18, y, room, 22), Qt.AlignVCenter, self.title)
        p.setPen(QColor(t["soft"]))
        p.setFont(font(13))
        p.drawText(QRectF(r.left() + 18, y + 24, room, box.height() + 2), Qt.TextWordWrap,
                   self.about)


class Pick(QWidget):
    """Строка с несколькими вариантами рядом."""
    chosen = Signal(int)
    # by lozanovvv_

    def __init__(self, parent, title, options, now):
        super().__init__(parent)
        self.title, self.options, self.now = title, options, now
        self.at = Glide(self, now, 240)
        self.setFixedHeight(62)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(title)

    def _boxes(self):
        # by lozanovvv_
        x, f = 0.0, QFontMetricsF(font(14, QFont.Medium))
        for text in self.options:
            w = f.horizontalAdvance(text) + 28
            yield QRectF(x, 25, w, 32)
            x += w + 6

    def mousePressEvent(self, e):
        for i, r in enumerate(self._boxes()):
            if r.contains(e.position()):
                self.now = i
                # by lozanovvv_
                self.at.aim(i)
                self.chosen.emit(i)

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(font(13))
        p.setPen(QColor(t["soft"]))
        p.drawText(QRectF(0, 0, self.width(), 18), Qt.AlignVCenter, self.title)
        p.setFont(font(14, QFont.Medium))
        # by lozanovvv_
        boxes, at = list(self._boxes()), self.at.now
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t["hover"]))
        for r in boxes:
            p.drawRoundedRect(r, 16, 16)
        a, b = boxes[int(at)], boxes[min(int(at) + 1, len(boxes) - 1)]
        k = at - int(at)
        mark = QRectF(a.x() + (b.x() - a.x()) * k, a.y(),
                      a.width() + (b.width() - a.width()) * k, a.height())
        p.setBrush(QColor(t["solid"]))
        # by lozanovvv_
        p.drawRoundedRect(mark, 16, 16)         # метка переезжает к выбранному варианту
        for text, r in zip(self.options, boxes):
            under = mark.intersected(r).width() / r.width()
            p.setPen(blend(t["ink"], t["on"], under))
            p.drawText(r, Qt.AlignCenter, text)


class Switch(QAbstractButton):
    def __init__(self, parent, title, on):
        super().__init__(parent)
        # by lozanovvv_
        self.title = title
        self.setCheckable(True)
        self.setChecked(on)
        self.level = Glide(self, on, 200)
        self.toggled.connect(self.level.aim)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(title)
        self.setFixedHeight(32)

    # by lozanovvv_
    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y, k = self.height() / 2, self.level.now
        track = QRectF(1, y - 10, 34, 20)
        p.setPen(QPen(QColor(SUN), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(blend(mix(t["soft"], 0.42), t["solid"], k))
        p.drawRoundedRect(track, 10, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(blend(t["face"], t["on"], k))
        # by lozanovvv_
        p.drawEllipse(QPointF(track.left() + 10 + 14 * k, y), 7, 7)
        p.setPen(QColor(t["ink"]))
        p.setFont(font(14, QFont.Medium))
        p.drawText(QRectF(46, 0, self.width() - 46, self.height()), Qt.AlignVCenter, self.title)


class Bridge(QObject):
    step = Signal(int, float, str)
    end = Signal(str)

# by lozanovvv_

class Window(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Window
                         | Qt.WindowMinimizeButtonHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Downdraft")
        self.setFixedSize(W, H)
        ru = (QApplication.instance().property("lang") or locale.getlocale()[0] or "").lower()
        self.choice = {"interface": "ru" if ru.startswith(("ru", "russian")) else "en",
                       # by lozanovvv_
                       "engine": "claude", "claude_access": "plan", "codex_access": "plan",
                       "talk": "open", "voice": "aidar", "hearing": "exact",
                       "autostart": True, "desktop": True, "models": True}
        old = work.saved()
        for key, known in (("interface", ("ru", "en")), ("engine", work.ENGINES),
                           ("claude_access", ("plan", "api")), ("codex_access", ("plan", "api")),
                           ("talk", ("open", "button")), ("hearing", ("fast", "exact")),
                           ("voice", ("aidar", "kseniya", "eugene", "off")),
                           ("autostart", (True, False))):
            if key == "voice":
                # by lozanovvv_
                old[key] = OLD_VOICES.get(old.get(key), old.get(key))
            if old.get(key) in known:
                self.choice[key] = old[key]
        self.folder = work.default_folder()
        self.others = False         # открыт список остальных ИИ
        self.page, self.state = 0, "ask"        # ask | run | done | fail
        self.progress = self.shown = 0.0
        self.stage, self.line, self.error = 0, "", ""
        self.parts = []
        self.work = None
        # by lozanovvv_
        self.grab_at = None
        here = work.HERE / "art"
        self.clouds = [QImage(str(here / n)) for n in ("far.png", "near.png")]
        self.fall = self.drift = self.speed = 0.0
        self.last = self.born = time.monotonic()
        self.ended = None           # когда установка закончилась удачно
        self.at = 0.0               # где сейчас точка шага
        self.fresh = 1.0            # появление новой строки этапа
        self.slide, self.way, self.shots = 1.0, 1, ()
        self.levels = {}            # какие карточки были отмечены до перерисовки
        # by lozanovvv_
        self.back, self.go = Pill(self), Pill(self, True)
        self.back.clicked.connect(self._back)
        self.go.clicked.connect(self._next)
        self.bridge = Bridge()
        self.bridge.step.connect(self._step)
        self.bridge.end.connect(self._end)
        self.clock = QTimer(self, interval=16, timeout=self._tick)
        self.clock.start()
        self.build(1)
        if moves:
            # by lozanovvv_
            self.setWindowOpacity(0)

    @property
    def t(self):
        return T[self.choice["interface"]]

    # --- страницы ---
    def _shot(self):
        """Снимок правой части окна без кнопок внизу."""
        return self.grab(QRect(ART + 8, 8, W - ART - 16, H - 86))
    # by lozanovvv_

    def _settle(self):
        """Переход закончен: снимки больше не нужны, работают настоящие кнопки."""
        self.slide, self.shots = 1.0, ()
        for w in self.parts:
            w.show()

    def build(self, way=0):
        """way: 1 вперёд, -1 назад, 0 без перехода."""
        self._settle()
        # by lozanovvv_
        old = self._shot() if way and moves and self.isVisible() else None
        for w in self.parts:
            w.hide()
            w.deleteLater()
        self.parts = []
        if self.state == "ask":
            (self._language, self._brain, self._options)[self.page]()
        t = self.t
        self.back.put(t["close"] if self.state in ("done", "fail") else
                      t["cancel"] if self.state == "run" or not self.page else t["back"])
        # by lozanovvv_
        self.go.put({"run": t["install"], "done": t["open"], "fail": t["again"]}.get(
            self.state, t["install"] if self.page == 2 else t["next"]))
        self.go.setVisible(self.state != "run")
        self.go.move(W - 32 - self.go.width(), H - 28 - self.go.height())
        self.back.move(ART + 36, H - 28 - self.back.height())
        if self.state != "run":
            self.go.setFocus()
        if way and moves:
            self.shots, self.way, self.slide = (old, self._shot()), way, 0.0
            self.speed = 1.1 * way
            # by lozanovvv_
            for w in self.parts:
                w.hide()
        self.update()

    def _add(self, w, y, h=None):
        w.setGeometry(ART + 36, y, W - ART - 68, h or w.height())
        w.show()
        self.parts.append(w)
        return w

    # by lozanovvv_
    def _cards(self, key, cards, high):
        for i, (value, title, about) in enumerate(cards):
            card = self._add(self._card(key + value, title, about, self.choice[key] == value),
                             150 + i * (high + 8), high)
            card.clicked.connect(lambda _=False, v=value: self._choose(key, v))

    def _card(self, key, title, about, on):
        """Карточка, которая помнит, была ли отмечена до перерисовки страницы."""
        was, self.levels[key] = self.levels.get(key, on), on
        return Card(self, title, about, on, was)
    # by lozanovvv_

    def _choose(self, key, value):
        self.choice[key] = value
        self.build()

    def _language(self):
        self._cards("interface", [("ru", "Русский", self.t["lang_ru"]),
                                  ("en", "English", self.t["lang_en"])], 78)

    def _brain(self):
        # by lozanovvv_
        """Три главных ИИ и «Другой», за которым остальные."""
        t, now = self.t, self.choice["engine"]
        if self.others:
            for i, (key, title) in enumerate(OTHERS):
                about = t.get(key) or t["paid"]
                card = self._add(self._card("other" + key, title, about, now == key), 124, 74)
                wide = (W - ART - 68 - 8) // 2
                card.setGeometry(ART + 36 + i % 2 * (wide + 8), 124 + i // 2 * 82, wide, 74)
                card.clicked.connect(lambda _=False, k=key: self._other(k))
            return
        # by lozanovvv_
        chosen = dict(OTHERS).get(now)
        for i, (key, title, about) in enumerate((
                ("claude", "Claude", t["claude"]), ("codex", "Codex", t["codex"]),
                ("gemini", "Gemini", t["gemini"]),
                ("", f"{t['other']}: {chosen}" if chosen else t["other"], t["other_c"]))):
            on = now == key if key else bool(chosen)
            card = self._add(self._card("main" + key, title, about, on), 118 + i * 66, 58)
            card.clicked.connect(lambda _=False, k=key: self._choose("engine", k) if k
                                 else self._other(None))
        access = now + "_access"
        # by lozanovvv_
        if access in self.choice:
            pick = self._add(Pick(self, t["access"], t["access_o"],
                                  int(self.choice[access] == "api")), 392)
            pick.chosen.connect(lambda n: self.choice.__setitem__(access, ("plan", "api")[n]))

    def _other(self, key):
        """Открывает список остальных или запоминает выбор из него."""
        self.others = key is None
        if key:
            self.choice["engine"] = key
        # by lozanovvv_
        self.build(1 if self.others else -1)

    def _options(self):
        t, c = self.t, self.choice
        for i, (key, title, options, values) in enumerate((
                ("talk", t["talk"], t["talk_o"], ["open", "button"]),
                ("voice", t["voice"], t["voice_o"], ["aidar", "kseniya", "eugene", "off"]),
                ("hearing", t["hear"], t["hear_o"], ["fast", "exact"]))):
            row = self._add(Pick(self, title, options, values.index(c[key])), 122 + i * 68)
            row.chosen.connect(lambda n, k=key, v=values: c.__setitem__(k, v[n]))
        # by lozanovvv_
        for i, key in enumerate(("autostart", "desktop", "models")):
            s = self._add(Switch(self, t[{"autostart": "auto", "desktop": "desk"}.get(key, key)],
                                 c[key]), 330 + i * 32)
            s.toggled.connect(lambda on, k=key: c.__setitem__(k, on))
        change = self._add(Link(self, t["change"]), 428, 22)
        wide = change.sizeHint().width()
        change.setGeometry(W - 32 - wide, 428, wide, 22)
        change.clicked.connect(self._folder)

    def _folder(self):
        # by lozanovvv_
        got = QFileDialog.getExistingDirectory(self, self.t["folder"], str(self.folder.parent))
        if got:
            p = Path(got)
            self.folder = p if p.name.lower() == "downdraft" else p / "Downdraft"
            self.build()

    # --- ход установки ---
    def _next(self):
        if self.state == "done":
            work.launch(self.folder, self._by_plan())
            # by lozanovvv_
            self.leave()
        elif self.state == "fail" or self.page == 2:
            self._run()
        else:
            self.others = False
            self.page += 1
            self.build(1)

    def _by_plan(self):
        """Claude по подписке: только ему вход открывает установщик."""
        # by lozanovvv_
        return self.choice["engine"] == "claude" and self.choice["claude_access"] == "plan"

    def leave(self):
        """Окно гаснет и закрывается."""
        if not moves:
            self.close()
            return
        self.fade = QVariantAnimation(self, duration=170, startValue=self.windowOpacity(),
                                      endValue=0.0)
        self.fade.valueChanged.connect(self.setWindowOpacity)
        # by lozanovvv_
        self.fade.finished.connect(self.close)
        self.fade.start()

    def _back(self):
        if self.state == "run":
            self.work.cancel()
        elif self.state == "ask" and self.others:
            self.others = False
            self.build(-1)
        elif self.state == "ask" and self.page:
            # by lozanovvv_
            self.page -= 1
            self.build(-1)
        else:
            self.leave()

    def _run(self):
        need = 8 if self.choice["models"] else 5
        place = self.folder
        while not place.exists():
            place = place.parent
        # by lozanovvv_
        free = shutil.disk_usage(place).free / 1e9
        self.progress = self.shown = 0.0
        if free < need and not (self.folder / ".venv").exists():
            self.state = "fail"
            self.error = self.t["space"].format(need, f"{free:.1f}")
            self.build(1)
            return
        self.state, self.stage, self.line, self.fresh = "run", 0, "", 1.0
        self.build(1)
        self.work = work.Work(self.folder, dict(self.choice), self.bridge.step.emit,
                              # by lozanovvv_
                              self.bridge.end.emit)
        self.work.start()

    def _step(self, stage, part, line):
        if stage != self.stage:
            self.fresh = 0.0
        self.stage, self.progress, self.line = stage, max(self.progress, part), line

    def _end(self, error):
        self.state = "fail" if error else "done"
        # by lozanovvv_
        self.error = self.t["stopped"] if error == "cancelled" else error
        self.ended = None if error else time.monotonic()
        self.build(1)
        self.activateWindow()

    def closeEvent(self, e):
        if self.work and self.work.is_alive():
            self.work.cancel()

    # --- рисование ---
    # by lozanovvv_
    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        aim = 0.55 if self.state == "run" else 0.0
        self.speed += (aim - self.speed) * min(1, dt * (2.2 if self.state == "done" else 4))
        self.fall += dt * self.speed
        self.drift += dt * 0.5
        self.at += ((3 if self.state != "ask" else self.page) - self.at) \
            * (min(1, dt * 11) if moves else 1)
        # by lozanovvv_
        self.shown += (self.progress - self.shown) * min(1, dt * 4)
        self.fresh = min(1.0, self.fresh + dt / 0.3)
        if moves and now - self.born < 0.4:
            self.setWindowOpacity(min(1.0, (now - self.born) / 0.22))
        self.update(0, 0, ART, H)
        if self.slide < 1:
            self.slide += dt / 0.34
            if self.slide >= 1:
                self._settle()
            self.update(ART, 0, W - ART, H)
        # by lozanovvv_
        elif self.state == "run":
            self.update(ART, 90, W - ART, 260)

    def _pages(self, p):
        """Прежняя страница уезжает и гаснет, новая приезжает на её место."""
        k = calm(self.slide)
        for shot, seen, x in ((self.shots[0], 1 - k * 1.8, -34 * k),
                              (self.shots[1], k, 46 * (1 - k))):
            if shot is not None and seen > 0:
                p.setOpacity(seen)
                # by lozanovvv_
                p.drawPixmap(QPointF(ART + 8 + x * self.way, 8), shot)
        p.setOpacity(1)

    def _sky(self, p, box, k=1.0):
        air = QLinearGradient(box.topLeft(), box.bottomLeft())
        for at, col in ((0, "#0f3350"), (0.4, "#3f7391"), (0.66, "#d99a8c"), (0.84, "#ffb27d"),
                        (1, "#ffe0a8")):
            air.setColorAt(at, QColor(col))
        p.fillRect(box, air)
        for img, side, pace, op in ((self.clouds[0], 460 * k, 0.5, 0.75),
                                    # by lozanovvv_
                                    (self.clouds[1], 640 * k, 1.0, 0.95)):
            if img.isNull():
                continue
            x = box.x() - (self.drift * 9 * pace * k) % side
            y = box.y() - (self.fall * 220 * pace * k) % side
            p.setOpacity(op)
            while y < box.bottom():
                at = x
                while at < box.right():
                    p.drawImage(QRectF(at, y, side + 0.5, side + 0.5), img)
                    # by lozanovvv_
                    at += side
                y += side
        p.setOpacity(1)

    def paintEvent(self, _):
        t, text, p = theme(), self.t, QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        whole = QPainterPath()
        whole.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 22, 22)
        p.setClipPath(whole)
        # by lozanovvv_
        p.fillRect(self.rect(), QColor(t["face"]))
        if self.shots:
            self._pages(p)
        else:
            self._page(p, t, text)
        self._art(p)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(t["line"]), 1))
        p.drawPath(whole)
    # by lozanovvv_

    def _page(self, p, t, text):
        x, wide = ART + 36, W - ART - 68
        head = {"run": ("run_t", "run_s"), "done": ("done_t", None), "fail": ("fail_t", None)}.get(
            self.state, (("lang_t", "lang_s"), ("ai_t", "other_s" if self.others else "ai_s"),
                         ("opt_t", "opt_s"))[self.page])
        p.setPen(QColor(t["ink"]))
        p.setFont(font(28, QFont.Bold))
        p.drawText(QRectF(x, 40, wide, 38), Qt.AlignVCenter, text[head[0]])
        p.setFont(font(14))
        # by lozanovvv_
        p.setPen(QColor(t["soft"]))
        if head[1]:
            p.drawText(QRectF(x, 80, wide, 40), Qt.TextWordWrap, text[head[1]])
        if self.state == "ask" and self.page == 2:
            f = QFontMetricsF(font(13))
            p.setFont(font(13))
            p.drawText(QRectF(x, 428, wide - 90, 22), Qt.AlignVCenter, text["folder"] + ": "
                       + f.elidedText(str(self.folder), Qt.ElideMiddle, wide - 160))
        elif self.state == "run":
            self._bar(p, x, wide)
        # by lozanovvv_
        elif self.state in ("done", "fail"):
            self._result(p, x, wide)

    def _art(self, p):
        box = QRectF(0, 0, ART, H)
        p.save()
        p.setClipRect(box, Qt.IntersectClip)
        self._sky(p, box)
        shade = QLinearGradient(0, 0, 0, H)
        shade.setColorAt(0, QColor(8, 22, 36, 150))
        # by lozanovvv_
        shade.setColorAt(0.6, QColor(8, 22, 36, 60))
        shade.setColorAt(1, QColor(8, 22, 36, 130))
        p.fillRect(box, shade)
        now = time.monotonic()
        age = now - self.born if moves else 9.0
        self._wind(p)
        c, r = QPointF(ART / 2, 176), 62 + 1.6 * math.sin(now * 1.3)
        c += QPointF(7 * math.sin(now * 1.7), 4 * math.sin(now * 2.3)) \
            * max(0.0, min(1.0, self.speed / 0.55)) * moves
        k = min(1.0, age / 0.95) - 1            # солнце падает сверху и чуть пружинит
        # by lozanovvv_
        c.setY(c.y() - 250 * (1 - (1 + 2.0 * k ** 3 + 1.0 * k ** 2)))
        glow = QRadialGradient(c, r * 1.9)
        glow.setColorAt(0.4, QColor(255, 190, 140, 90))
        glow.setColorAt(1, QColor(255, 190, 140, 0))
        p.fillRect(QRectF(c.x() - 130, c.y() - 130, 260, 260), glow)
        disc = QPainterPath()
        disc.addEllipse(c, r, r)
        p.save()
        p.setClipPath(disc, Qt.IntersectClip)
        self._sky(p, QRectF(c.x() - r, c.y() - r, r * 2, r * 2), 0.42)
        # by lozanovvv_
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 150), 3))
        p.drawEllipse(c, r, r)
        if self.ended:
            self._landed(p, c, r, now - self.ended if moves else 9.0)
        k = calm((age - 0.4) / 0.5)
        p.setOpacity(k)
        p.setPen(QColor("#ffffff"))
        p.setFont(font(33, QFont.Bold))
        # by lozanovvv_
        p.drawText(QRectF(0, 262 + 12 * (1 - k), ART, 44), Qt.AlignCenter, "Downdraft")
        p.setFont(font(13, QFont.Medium))
        for i, name in enumerate(self.t["steps"]):
            k = calm((age - 0.55 - i * 0.07) / 0.4)
            p.setOpacity(k)
            y, near = 344 + i * 30, max(0.0, min(1.0, self.at - i + 1))
            dot, past = QPointF(62, y + 10), max(0.0, min(1.0, self.at - i))
            p.setPen(QPen(QColor(255, 255, 255, 130), 1.4))
            p.setBrush(mix("#ffffff", past))
            p.drawEllipse(dot, 5, 5)
            # by lozanovvv_
            p.setPen(QColor(255, 255, 255, int(165 + 90 * near)))
            p.drawText(QRectF(80 + 8 * (1 - k), y, 180, 20), Qt.AlignVCenter, name)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(SUN))         # оранжевая точка едет от шага к шагу
        p.drawEllipse(QPointF(62, 354 + self.at * 30), 5.8, 5.8)
        p.setOpacity(1)
        p.setFont(font(10))
        p.setPen(QColor(255, 255, 255, 110))
        p.drawText(QRectF(0, H - 26, ART, 14), Qt.AlignCenter,
                   f"{work.version()}   by lozanovvv_")
        # by lozanovvv_
        p.restore()

    def _wind(self, p):
        """Штрихи встречного ветра: видны, только пока небо летит."""
        force = min(1.0, abs(self.speed) / 0.55)
        if force < 0.04 or not moves:
            return
        for i in range(11):
            x = 14 + (i * 97) % (ART - 28)
            long = 34 + (i * 41) % 60
            # by lozanovvv_
            y = H - (self.fall * (900 + i * 60) + i * 173) % (H + long * 2)
            line = QLinearGradient(x, y, x, y + long)
            line.setColorAt(0, QColor(255, 255, 255, int(95 * force)))
            line.setColorAt(1, QColor(255, 255, 255, 0))
            p.setPen(QPen(line, 1.5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, y), QPointF(x, y + long))

    def _landed(self, p, c, r, age):
        """Готово: от солнца расходятся два кольца, в нём рисуется галочка."""
        p.setBrush(Qt.NoBrush)
        # by lozanovvv_
        for late in (0.0, 0.22):
            k = (age - late) / 1.0
            if 0 < k < 1:
                p.setPen(QPen(QColor(255, 224, 190, int(200 * (1 - k))), 3 * (1 - k) + 0.5))
                p.drawEllipse(c, r + 66 * calm(k), r + 66 * calm(k))
        k = calm(age / 0.4)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 30, 46, int(105 * k)))
        p.drawEllipse(c, r - 1, r - 1)
        Card.tick(p, c, 6, calm((age - 0.2) / 0.55), "#ffffff", 8)
    # by lozanovvv_

    def _bar(self, p, x, wide):
        t = theme()
        p.setPen(QColor(t["ink"]))
        p.setFont(font(44, QFont.Bold))
        p.drawText(QRectF(x, 150, wide, 56), Qt.AlignVCenter, f"{int(self.shown * 100)}%")
        track = QRectF(x, 222, wide, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t["hover"]))
        p.drawRoundedRect(track, 5, 5)
        # by lozanovvv_
        fill = QRectF(track)
        fill.setWidth(max(10.0, wide * self.shown))
        air = QLinearGradient(track.topLeft(), track.topRight())
        air.setColorAt(0, QColor("#3f7391"))
        air.setColorAt(0.6, QColor("#e58f82"))
        air.setColorAt(1, QColor("#ffb27d"))
        p.setBrush(air)
        p.drawRoundedRect(fill, 5, 5)
        if moves:                       # блик бежит по полосе, видно, что работа идёт
            at = x - 120 + (time.monotonic() % 1.9) / 1.9 * (fill.width() + 240)
            # by lozanovvv_
            shine = QLinearGradient(at - 70, 0, at + 70, 0)
            for k, a in ((0, 0), (0.5, 130), (1, 0)):
                shine.setColorAt(k, QColor(255, 255, 255, a))
            p.setBrush(shine)
            p.drawRoundedRect(fill, 5, 5)
        k = calm(self.fresh) if moves else 1
        p.setFont(font(15, QFont.DemiBold))
        p.setPen(mix(t["ink"], k))
        p.drawText(QRectF(x, 250 + 9 * (1 - k), wide, 24), Qt.AlignVCenter, self.t["stages"][self.stage])
        p.setFont(font(12))
        # by lozanovvv_
        p.setPen(QColor(t["soft"]))
        p.drawText(QRectF(x, 276, wide, 20), Qt.AlignVCenter,
                   QFontMetricsF(font(12)).elidedText(self.line, Qt.ElideRight, wide))

    def _result(self, p, x, wide):
        t, text = theme(), self.t
        if self.state == "done":
            engine = self.choice["engine"]
            more = [text["done_s"], text["done_login"] if self._by_plan() else text["done_key"]
                    if engine != "ollama" else ""]
            # by lozanovvv_
            if MAC:
                more.append(text["done_mac"])
            body = "\n\n".join(m for m in more if m)
        else:
            body = f"{self.error}\n\n{text['fail_s']}{work.LOG}"
        p.setFont(font(15))
        p.setPen(QColor(t["ink"]))
        p.drawText(QRectF(x, 104, wide, 330), Qt.TextWordWrap | Qt.TextWrapAnywhere, body) \
            if self.state == "fail" else \
            p.drawText(QRectF(x, 104, wide, 330), Qt.TextWordWrap, body)
    # by lozanovvv_

    # --- окно двигается за любое пустое место ---
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.grab_at = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.grab_at is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self.grab_at)

    # by lozanovvv_
    def mouseReleaseEvent(self, e):
        self.grab_at = None


class Link(QAbstractButton):
    def __init__(self, parent, text):
        super().__init__(parent)
        self.setText(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
    # by lozanovvv_

    def sizeHint(self):
        s = self.minimumSize()
        s.setWidth(int(QFontMetricsF(font(13, QFont.DemiBold)).horizontalAdvance(self.text())) + 6)
        return s

    def paintEvent(self, _):
        p = QPainter(self)
        f = font(13, QFont.DemiBold)
        f.setUnderline(self.underMouse() or self.hasFocus())
        # by lozanovvv_
        p.setFont(f)
        p.setPen(QColor(theme()["ink"]))
        p.drawText(self.rect(), Qt.AlignRight | Qt.AlignVCenter, self.text())


def silent(args):
    """Без окна, для проверки: --silent ПАПКА claude|codex|gemini|ollama."""
    ended = []
    choice = {"interface": "en", "engine": args[1], "claude_access": "plan",
              "codex_access": "plan", "talk": "open", "voice": "off",
              # by lozanovvv_
              "hearing": "exact", "autostart": False, "desktop": False, "models": False}
    last = [None]

    def step(stage, part, line):
        if stage != last[0]:
            last[0] = stage
            print(f"{part * 100:3.0f}% {T['en']['stages'][stage]}", flush=True)
    job = work.Work(args[0], choice, step, ended.append)
    job.start()
    job.join()
    # by lozanovvv_
    print("result:", ended[0] or "ok", flush=True)
    if ended[0]:
        print(work.LOG.read_text(encoding="utf-8")[-3000:], flush=True)
    return 1 if ended[0] else 0


def main():
    global family
    if "--silent" in sys.argv:
        return silent(sys.argv[sys.argv.index("--silent") + 1:])
    # by lozanovvv_
    app = QApplication(sys.argv)
    for f in sorted((work.payload() / "downdraft/fonts").glob("*.ttf")):
        n = QFontDatabase.addApplicationFont(str(f))
        names = QFontDatabase.applicationFontFamilies(n) if n >= 0 else []
        if "Onest" in names or names and family == "Segoe UI":
            family = "Onest" if "Onest" in names else names[0]
    app.setWindowIcon(QIcon(str(work.payload() / ("Downdraft.icns" if MAC else "Downdraft.ico"))))
    if sys.platform == "win32":
        lang = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        app.setProperty("lang", "ru" if lang == 0x19 else "en")
    # by lozanovvv_
    elif MAC:
        out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True,
                             text=True).stdout
        app.setProperty("lang", "ru" if '"ru' in out[:12] or "ru-" in out[:20] else "en")
    w = Window()
    w.show()
    w.raise_()
    w.activateWindow()
    return app.exec()

# by lozanovvv_

if __name__ == "__main__":
    sys.exit(main())
