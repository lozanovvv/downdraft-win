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
from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QIcon, QImage,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
                           QRadialGradient)
from PySide6.QtWidgets import QAbstractButton, QApplication, QFileDialog, QWidget

import work
from texts import MAC, T

W, H, ART = 800, 540, 280
# by lozanovvv_
LIGHT = {"face": "#fdfdfc", "ink": "#13212c", "soft": "#647480", "hover": "#edf0f1",
         "line": "#dfe5e8", "solid": "#13212c", "on": "#ffffff"}
DARK = {"face": "#17222b", "ink": "#f1f5f6", "soft": "#93a5b1", "hover": "#24323d",
        "line": "#2f404d", "solid": "#f1f5f6", "on": "#13212c"}
SUN = "#ff9f6b"
family = "Segoe UI"


def theme():
    dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    # by lozanovvv_
    return DARK if dark else LIGHT


def font(px, weight=QFont.Normal):
    f = QFont(family)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f

# by lozanovvv_

def mix(color, a):
    c = QColor(color)
    c.setAlphaF(a)
    return c


OTHERS = [("deepseek", "DeepSeek"), ("grok", "Grok"), ("qwen", "Qwen"), ("kimi", "Kimi"),
          ("glm", "GLM"), ("mistral", "Mistral"), ("openrouter", "OpenRouter"),
          ("ollama", "Ollama")]
# by lozanovvv_


class Pill(QAbstractButton):
    """Кнопка внизу окна."""

    def __init__(self, parent, solid=False):
        super().__init__(parent)
        self.solid = solid
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
    # by lozanovvv_

    def put(self, text):
        self.setText(text)
        self.setAccessibleName(text)
        self.setFixedSize(int(QFontMetricsF(font(15, QFont.DemiBold)).horizontalAdvance(text))
                          + 44, 42)

    def enterEvent(self, e):
        self.update()

    # by lozanovvv_
    leaveEvent = enterEvent

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        p.setPen(QPen(QColor(SUN), 2) if self.hasFocus() else Qt.NoPen)
        over = self.underMouse()
        p.setBrush(mix(t["solid"], 0.85 if over else 1) if self.solid
                   else QColor(t["line"] if over else t["hover"]))
        # by lozanovvv_
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(font(15, QFont.DemiBold))
        p.setPen(QColor(t["on"] if self.solid else t["ink"]))
        p.drawText(r, Qt.AlignCenter, self.text())


class Card(QAbstractButton):
    """Большой вариант с пояснением."""

    def __init__(self, parent, title, about, on):
        # by lozanovvv_
        super().__init__(parent)
        self.title, self.about, self.on = title, about, on
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(f"{title}. {about}")

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent
    # by lozanovvv_

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        p.setBrush(QColor(t["hover"]) if self.on or self.underMouse() else Qt.NoBrush)
        p.setPen(QPen(QColor(SUN if self.on or self.hasFocus() else t["line"]),
                      2 if self.on else 1.2))
        p.drawRoundedRect(r, 16, 16)
        c = QPointF(r.right() - 26, r.center().y())
        # by lozanovvv_
        p.setBrush(QColor(SUN) if self.on else Qt.NoBrush)
        p.setPen(Qt.NoPen if self.on else QPen(QColor(t["line"]), 1.6))
        p.drawEllipse(c, 9, 9)
        if self.on:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#13212c"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline(QPolygonF([c + QPointF(-4, 0), c + QPointF(-1, 3), c + QPointF(4, -3)]))
        p.setPen(QColor(t["ink"]))
        p.setFont(font(16, QFont.DemiBold))
        room = r.width() - 76
        # by lozanovvv_
        box = QFontMetricsF(font(13)).boundingRect(QRectF(0, 0, room, 100), Qt.TextWordWrap,
                                                   self.about)
        y = r.center().y() - (24 + box.height()) / 2
        p.drawText(QRectF(r.left() + 18, y, room, 22), Qt.AlignVCenter, self.title)
        p.setPen(QColor(t["soft"]))
        p.setFont(font(13))
        p.drawText(QRectF(r.left() + 18, y + 24, room, box.height() + 2), Qt.TextWordWrap,
                   self.about)


# by lozanovvv_
class Pick(QWidget):
    """Строка с несколькими вариантами рядом."""
    chosen = Signal(int)

    def __init__(self, parent, title, options, now):
        super().__init__(parent)
        self.title, self.options, self.now = title, options, now
        self.setFixedHeight(62)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(title)
    # by lozanovvv_

    def _boxes(self):
        x, f = 0.0, QFontMetricsF(font(14, QFont.Medium))
        for text in self.options:
            w = f.horizontalAdvance(text) + 28
            yield QRectF(x, 25, w, 32)
            x += w + 6

    def mousePressEvent(self, e):
        for i, r in enumerate(self._boxes()):
            # by lozanovvv_
            if r.contains(e.position()):
                self.now = i
                self.chosen.emit(i)
                self.update()

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(font(13))
        p.setPen(QColor(t["soft"]))
        # by lozanovvv_
        p.drawText(QRectF(0, 0, self.width(), 18), Qt.AlignVCenter, self.title)
        p.setFont(font(14, QFont.Medium))
        for i, r in enumerate(self._boxes()):
            on = i == self.now
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(t["solid"] if on else t["hover"]))
            p.drawRoundedRect(r, 16, 16)
            p.setPen(QColor(t["on"] if on else t["ink"]))
            p.drawText(r, Qt.AlignCenter, self.options[i])

# by lozanovvv_

class Switch(QAbstractButton):
    def __init__(self, parent, title, on):
        super().__init__(parent)
        self.title = title
        self.setCheckable(True)
        self.setChecked(on)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(title)
        # by lozanovvv_
        self.setFixedHeight(32)

    def paintEvent(self, _):
        t, p = theme(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y, on = self.height() / 2, self.isChecked()
        track = QRectF(1, y - 10, 34, 20)
        p.setPen(QPen(QColor(SUN), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor(t["solid"]) if on else mix(t["soft"], 0.42))
        p.drawRoundedRect(track, 10, 10)
        # by lozanovvv_
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t["on"] if on else t["face"]))
        p.drawEllipse(QPointF(track.right() - 10 if on else track.left() + 10, y), 7, 7)
        p.setPen(QColor(t["ink"]))
        p.setFont(font(14, QFont.Medium))
        p.drawText(QRectF(46, 0, self.width() - 46, self.height()), Qt.AlignVCenter, self.title)


class Bridge(QObject):
    step = Signal(int, float, str)
    # by lozanovvv_
    end = Signal(str)


class Window(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Window
                         | Qt.WindowMinimizeButtonHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Downdraft")
        self.setFixedSize(W, H)
        # by lozanovvv_
        ru = (QApplication.instance().property("lang") or locale.getlocale()[0] or "").lower()
        self.choice = {"interface": "ru" if ru.startswith(("ru", "russian")) else "en",
                       "engine": "claude", "claude_access": "plan", "codex_access": "plan",
                       "talk": "open", "voice": "dmitri", "hearing": "exact",
                       "autostart": True, "desktop": True, "models": True}
        old = work.saved()
        for key, known in (("interface", ("ru", "en")), ("engine", work.ENGINES),
                           ("claude_access", ("plan", "api")), ("codex_access", ("plan", "api")),
                           ("talk", ("open", "button")), ("hearing", ("fast", "exact")),
                           ("voice", ("dmitri", "denis", "irina", "off")),
                           # by lozanovvv_
                           ("autostart", (True, False))):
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
        self.fall = self.drift = 0.0
        self.last = time.monotonic()
        self.back, self.go = Pill(self), Pill(self, True)
        self.back.clicked.connect(self._back)
        self.go.clicked.connect(self._next)
        self.bridge = Bridge()
        self.bridge.step.connect(self._step)
        # by lozanovvv_
        self.bridge.end.connect(self._end)
        self.clock = QTimer(self, interval=16, timeout=self._tick)
        self.clock.start()
        self.build()

    @property
    def t(self):
        return T[self.choice["interface"]]

    # --- страницы ---
    # by lozanovvv_
    def build(self):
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
        self.update()

    def _add(self, w, y, h=None):
        # by lozanovvv_
        w.setGeometry(ART + 36, y, W - ART - 68, h or w.height())
        w.show()
        self.parts.append(w)
        return w

    def _cards(self, key, cards, high):
        for i, (value, title, about) in enumerate(cards):
            card = self._add(Card(self, title, about, self.choice[key] == value),
                             150 + i * (high + 8), high)
            card.clicked.connect(lambda _=False, v=value: self._choose(key, v))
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
                card = self._add(Card(self, title, about, now == key), 124, 74)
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
            card = self._add(Card(self, title, about, on), 118 + i * 66, 58)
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
        self.build()

    def _options(self):
        t, c = self.t, self.choice
        for i, (key, title, options, values) in enumerate((
                ("talk", t["talk"], t["talk_o"], ["open", "button"]),
                ("voice", t["voice"], t["voice_o"], ["dmitri", "denis", "irina", "off"]),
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
            self.close()
        elif self.state == "fail" or self.page == 2:
            self._run()
        else:
            self.others = False
            self.page += 1
            self.build()

    def _by_plan(self):
        """Claude по подписке: только ему вход открывает установщик."""
        # by lozanovvv_
        return self.choice["engine"] == "claude" and self.choice["claude_access"] == "plan"

    def _back(self):
        if self.state == "run":
            self.work.cancel()
        elif self.state == "ask" and self.others:
            self.others = False
            self.build()
        elif self.state == "ask" and self.page:
            self.page -= 1
            # by lozanovvv_
            self.build()
        else:
            self.close()

    def _run(self):
        need = 7 if self.choice["models"] else 5
        place = self.folder
        while not place.exists():
            place = place.parent
        free = shutil.disk_usage(place).free / 1e9
        # by lozanovvv_
        self.progress = self.shown = 0.0
        if free < need and not (self.folder / ".venv").exists():
            self.state = "fail"
            self.error = self.t["space"].format(need, f"{free:.1f}")
            self.build()
            return
        self.state, self.stage, self.line = "run", 0, ""
        self.build()
        self.work = work.Work(self.folder, dict(self.choice), self.bridge.step.emit,
                              self.bridge.end.emit)
        # by lozanovvv_
        self.work.start()

    def _step(self, stage, part, line):
        self.stage, self.progress, self.line = stage, max(self.progress, part), line

    def _end(self, error):
        self.state = "fail" if error else "done"
        self.error = self.t["stopped"] if error == "cancelled" else error
        self.build()
        self.activateWindow()
    # by lozanovvv_

    def closeEvent(self, e):
        if self.work and self.work.is_alive():
            self.work.cancel()

    # --- рисование ---
    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        # by lozanovvv_
        self.fall += dt * (0.5 if self.state == "run" else 0.0)
        self.drift += dt * 0.5
        self.shown += (self.progress - self.shown) * min(1, dt * 4)
        self.update(0, 0, ART, H)
        if self.state == "run":
            self.update(ART, 90, W - ART, 260)

    def _sky(self, p, box, k=1.0):
        air = QLinearGradient(box.topLeft(), box.bottomLeft())
        for at, col in ((0, "#0f3350"), (0.4, "#3f7391"), (0.66, "#d99a8c"), (0.84, "#ffb27d"),
                        # by lozanovvv_
                        (1, "#ffe0a8")):
            air.setColorAt(at, QColor(col))
        p.fillRect(box, air)
        for img, side, pace, op in ((self.clouds[0], 460 * k, 0.5, 0.75),
                                    (self.clouds[1], 640 * k, 1.0, 0.95)):
            if img.isNull():
                continue
            x = box.x() - (self.drift * 9 * pace * k) % side
            y = box.y() - (self.fall * 220 * pace * k) % side
            p.setOpacity(op)
            # by lozanovvv_
            while y < box.bottom():
                at = x
                while at < box.right():
                    p.drawImage(QRectF(at, y, side + 0.5, side + 0.5), img)
                    at += side
                y += side
        p.setOpacity(1)

    def paintEvent(self, _):
        t, text, p = theme(), self.t, QPainter(self)
        # by lozanovvv_
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        whole = QPainterPath()
        whole.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 22, 22)
        p.setClipPath(whole)
        p.fillRect(self.rect(), QColor(t["face"]))
        self._art(p)
        x, wide = ART + 36, W - ART - 68
        head = {"run": ("run_t", "run_s"), "done": ("done_t", None), "fail": ("fail_t", None)}.get(
            self.state, (("lang_t", "lang_s"), ("ai_t", "other_s" if self.others else "ai_s"),
                         ("opt_t", "opt_s"))[self.page])
        # by lozanovvv_
        p.setPen(QColor(t["ink"]))
        p.setFont(font(28, QFont.Bold))
        p.drawText(QRectF(x, 40, wide, 38), Qt.AlignVCenter, text[head[0]])
        p.setFont(font(14))
        p.setPen(QColor(t["soft"]))
        if head[1]:
            p.drawText(QRectF(x, 80, wide, 40), Qt.TextWordWrap, text[head[1]])
        if self.state == "ask" and self.page == 2:
            f = QFontMetricsF(font(13))
            p.setFont(font(13))
            # by lozanovvv_
            p.drawText(QRectF(x, 428, wide - 90, 22), Qt.AlignVCenter, text["folder"] + ": "
                       + f.elidedText(str(self.folder), Qt.ElideMiddle, wide - 160))
        elif self.state == "run":
            self._bar(p, x, wide)
        elif self.state in ("done", "fail"):
            self._result(p, x, wide)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(t["line"]), 1))
        p.drawPath(whole)
    # by lozanovvv_

    def _art(self, p):
        box = QRectF(0, 0, ART, H)
        p.save()
        p.setClipRect(box, Qt.IntersectClip)
        self._sky(p, box)
        shade = QLinearGradient(0, 0, 0, H)
        shade.setColorAt(0, QColor(8, 22, 36, 150))
        shade.setColorAt(0.6, QColor(8, 22, 36, 60))
        shade.setColorAt(1, QColor(8, 22, 36, 130))
        # by lozanovvv_
        p.fillRect(box, shade)
        c, r = QPointF(ART / 2, 176), 62 + 1.6 * math.sin(time.monotonic() * 1.3)
        glow = QRadialGradient(c, r * 1.9)
        glow.setColorAt(0.4, QColor(255, 190, 140, 90))
        glow.setColorAt(1, QColor(255, 190, 140, 0))
        p.fillRect(QRectF(c.x() - 130, c.y() - 130, 260, 260), glow)
        disc = QPainterPath()
        disc.addEllipse(c, r, r)
        p.save()
        p.setClipPath(disc, Qt.IntersectClip)
        # by lozanovvv_
        self._sky(p, QRectF(c.x() - r, c.y() - r, r * 2, r * 2), 0.42)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 150), 3))
        p.drawEllipse(c, r, r)
        p.setPen(QColor("#ffffff"))
        p.setFont(font(33, QFont.Bold))
        p.drawText(QRectF(0, 262, ART, 44), Qt.AlignCenter, "Downdraft")
        p.setFont(font(13, QFont.Medium))
        for i, name in enumerate(self.t["steps"]):
            # by lozanovvv_
            now = 3 if self.state != "ask" else self.page
            y = 344 + i * 30
            dot = QPointF(62, y + 10)
            p.setPen(Qt.NoPen if i <= now else QPen(QColor(255, 255, 255, 130), 1.4))
            p.setBrush(QColor(SUN) if i == now else QColor("#ffffff") if i < now else Qt.NoBrush)
            p.drawEllipse(dot, 5, 5)
            p.setPen(QColor(255, 255, 255, 255 if i <= now else 165))
            p.drawText(QRectF(80, y, 180, 20), Qt.AlignVCenter, name)
        p.setFont(font(10))
        p.setPen(QColor(255, 255, 255, 110))
        # by lozanovvv_
        p.drawText(QRectF(0, H - 26, ART, 14), Qt.AlignCenter,
                   f"{work.version()}   by lozanovvv_")
        p.restore()

    def _bar(self, p, x, wide):
        t = theme()
        p.setPen(QColor(t["ink"]))
        p.setFont(font(44, QFont.Bold))
        p.drawText(QRectF(x, 150, wide, 56), Qt.AlignVCenter, f"{int(self.shown * 100)}%")
        track = QRectF(x, 222, wide, 10)
        # by lozanovvv_
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t["hover"]))
        p.drawRoundedRect(track, 5, 5)
        fill = QRectF(track)
        fill.setWidth(max(10.0, wide * self.shown))
        air = QLinearGradient(track.topLeft(), track.topRight())
        air.setColorAt(0, QColor("#3f7391"))
        air.setColorAt(0.6, QColor("#e58f82"))
        air.setColorAt(1, QColor("#ffb27d"))
        p.setBrush(air)
        # by lozanovvv_
        p.drawRoundedRect(fill, 5, 5)
        p.setFont(font(15, QFont.DemiBold))
        p.setPen(QColor(t["ink"]))
        p.drawText(QRectF(x, 250, wide, 24), Qt.AlignVCenter, self.t["stages"][self.stage])
        p.setFont(font(12))
        p.setPen(QColor(t["soft"]))
        p.drawText(QRectF(x, 276, wide, 20), Qt.AlignVCenter,
                   QFontMetricsF(font(12)).elidedText(self.line, Qt.ElideRight, wide))

    def _result(self, p, x, wide):
        # by lozanovvv_
        t, text = theme(), self.t
        if self.state == "done":
            engine = self.choice["engine"]
            more = [text["done_s"], text["done_login"] if self._by_plan() else text["done_key"]
                    if engine != "ollama" else ""]
            if MAC:
                more.append(text["done_mac"])
            body = "\n\n".join(m for m in more if m)
        else:
            body = f"{self.error}\n\n{text['fail_s']}{work.LOG}"
        # by lozanovvv_
        p.setFont(font(15))
        p.setPen(QColor(t["ink"]))
        p.drawText(QRectF(x, 104, wide, 330), Qt.TextWordWrap | Qt.TextWrapAnywhere, body) \
            if self.state == "fail" else \
            p.drawText(QRectF(x, 104, wide, 330), Qt.TextWordWrap, body)

    # --- окно двигается за любое пустое место ---
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.grab_at = e.globalPosition().toPoint() - self.pos()
    # by lozanovvv_

    def mouseMoveEvent(self, e):
        if self.grab_at is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self.grab_at)

    def mouseReleaseEvent(self, e):
        self.grab_at = None


class Link(QAbstractButton):
    # by lozanovvv_
    def __init__(self, parent, text):
        super().__init__(parent)
        self.setText(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def sizeHint(self):
        s = self.minimumSize()
        s.setWidth(int(QFontMetricsF(font(13, QFont.DemiBold)).horizontalAdvance(self.text())) + 6)
        return s
    # by lozanovvv_

    def paintEvent(self, _):
        p = QPainter(self)
        f = font(13, QFont.DemiBold)
        f.setUnderline(self.underMouse() or self.hasFocus())
        p.setFont(f)
        p.setPen(QColor(theme()["ink"]))
        p.drawText(self.rect(), Qt.AlignRight | Qt.AlignVCenter, self.text())


# by lozanovvv_
def silent(args):
    """Без окна, для проверки: --silent ПАПКА claude|codex|gemini|ollama."""
    ended = []
    choice = {"interface": "en", "engine": args[1], "claude_access": "plan",
              "codex_access": "plan", "talk": "open", "voice": "off",
              "hearing": "exact", "autostart": False, "desktop": False, "models": False}
    last = [None]

    def step(stage, part, line):
        if stage != last[0]:
            # by lozanovvv_
            last[0] = stage
            print(f"{part * 100:3.0f}% {T['en']['stages'][stage]}", flush=True)
    job = work.Work(args[0], choice, step, ended.append)
    job.start()
    job.join()
    print("result:", ended[0] or "ok", flush=True)
    if ended[0]:
        print(work.LOG.read_text(encoding="utf-8")[-3000:], flush=True)
    return 1 if ended[0] else 0

# by lozanovvv_

def main():
    global family
    if "--silent" in sys.argv:
        return silent(sys.argv[sys.argv.index("--silent") + 1:])
    app = QApplication(sys.argv)
    for f in sorted((work.payload() / "downdraft/fonts").glob("*.ttf")):
        n = QFontDatabase.addApplicationFont(str(f))
        names = QFontDatabase.applicationFontFamilies(n) if n >= 0 else []
        if "Onest" in names or names and family == "Segoe UI":
            # by lozanovvv_
            family = "Onest" if "Onest" in names else names[0]
    app.setWindowIcon(QIcon(str(work.payload() / ("Downdraft.icns" if MAC else "Downdraft.ico"))))
    if sys.platform == "win32":
        lang = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        app.setProperty("lang", "ru" if lang == 0x19 else "en")
    elif MAC:
        out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True,
                             text=True).stdout
        app.setProperty("lang", "ru" if '"ru' in out[:12] or "ru-" in out[:20] else "en")
    w = Window()
    # by lozanovvv_
    w.show()
    w.raise_()
    w.activateWindow()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
