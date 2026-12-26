"""Сборка всех частей."""
import shutil
import subprocess
import sys
import threading
import time
import webbrowser

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit, QMessageBox
# by lozanovvv_

from . import __version__, config, eyes, fast, keys, setup, ui, update, win, words
from .api_engine import SITES, key_site
from .brain import TITLES, Brain, quiet_children
from .config import log
from .ears import Ears
from .hands import Hands
from .mouth import Mouth
from .words import tr

# by lozanovvv_
MAC = sys.platform == "darwin"
if MAC:
    from .mac_hooks import Hooks
else:
    from .hooks import Hooks


class App(QObject):
    # сигналы переносят события из рабочих потоков в поток интерфейса
    s_partial = Signal(str, str)
    # by lozanovvv_
    s_final = Signal(str)
    s_level = Signal(float)
    s_status = Signal(str)
    s_ready = Signal()
    s_state = Signal(str, str)
    s_reply = Signal(str, bool)
    s_marks = Signal(list)
    s_move = Signal(int, int)
    s_click = Signal(int, int)
    s_ask = Signal(str)
    # by lozanovvv_
    s_ask_end = Signal()
    s_hotkey = Signal()
    s_stop = Signal()
    s_talk = Signal(bool)
    s_models = Signal(dict)
    s_voice = Signal(float)
    s_switch = Signal(str)
    s_update = Signal(str)

    def __init__(self, hidden=False):
        # by lozanovvv_
        super().__init__()
        self.cfg = config.Config()
        self.panel, self.overlay = ui.Panel(), ui.Overlay()
        self._stream()
        self.panel.by_button = self.cfg["talk"] == "button"
        self.panel.free = self.cfg["allow_all"]
        self.talk_from = 0.0        # когда нажали кнопку разговора
        self.one_phrase = False     # короткое нажатие: слушаем одну фразу
        self.owed = False           # фраза по кнопке ещё распознаётся
        self.answer, self.answer_ready = False, threading.Event()
        # by lozanovvv_
        self.asking = False
        self.last_use = time.monotonic()
        self.voice_ready = False
        self.words = []             # прошлый вариант распознанной фразы
        self.handled = ""           # простая команда, выполненная до конца фразы
        eyes.start()
        eyes.watch()
        threading.Thread(target=win.load_apps, daemon=True).start()
        self.hands = Hands(self.cfg, self._confirm, self.s_move.emit, self.s_click.emit)
        self.brain = Brain(self.cfg, self.hands, self.s_state.emit, self.s_reply.emit,
                           # by lozanovvv_
                           self.s_marks.emit, self.s_models.emit, self.s_switch.emit)
        self.ears = Ears(self.cfg, self.s_partial.emit, self.s_final.emit, self.s_level.emit,
                         self.s_status.emit, self.s_ready.emit)
        self.mouth = Mouth(self.cfg, self.s_voice.emit, self.s_status.emit,
                           lambda: self.ears.phrase.active)
        self.ears.deaf = self.mouth.deaf
        self.told = ""              # ответ, озвученный до конца задачи
        self.ears.rec.words = self._open_names
        mics = self._mics()
        self.tray = ui.Tray(self.cfg, mics)
        # by lozanovvv_
        self.panel.settings(self.cfg, mics)
        self._wire()
        self.tray.show()
        self.brain.start()
        self.ears.start()
        self.mouth.start()
        self.hooks = Hooks(self.hands, self.s_hotkey.emit, self.s_stop.emit,
                           self.s_talk.emit)
        problem = self.hooks.start(self.cfg["hotkey"])
        try:
            # by lozanovvv_
            config.set_autostart(self.cfg["autostart"])
        except OSError as e:
            log.warning("autostart: %s", e)
        self.fresh = ""             # скачанная версия ждёт удобного момента
        self.updater = update.Updater(self.cfg, self.s_update.emit)
        self.updater.start()
        QTimer.singleShot(30_000, self._settled)
        self.idle = QTimer(self, interval=10_000, timeout=self._idle)
        self.idle.start()
        if problem:
            # by lozanovvv_
            self.panel.say(problem)
        if not hidden or problem:
            self.panel.appear()
        if not hidden and self.cfg["talk"] == "open":
            self._mic_on()

    @staticmethod
    def _mics():
        try:
            import sounddevice as sd
            # by lozanovvv_
            api = sd.default.hostapi
            return [(i, d["name"]) for i, d in enumerate(sd.query_devices())
                    if d["max_input_channels"] > 0 and d["hostapi"] == api]
        except Exception as e:
            log.warning("microphones: %r", e)
            return []

    @staticmethod
    def _open_names():
        """Имена открытых программ помогают расслышать их в речи."""
        # by lozanovvv_
        names = []
        for w in win.app_windows()[:12]:
            name = win.exe_name(w.pid).removesuffix(".exe").replace("_", " ").title()
            if name and name.isascii() and name not in names:
                names.append(name)
        return ", ".join(names[:8])

    def _wire(self):
        p = self.panel
        self.s_partial.connect(self._partial)
        # by lozanovvv_
        self.s_final.connect(self._heard)
        self.s_level.connect(lambda v: setattr(p, "level", v))
        self.s_voice.connect(lambda v: setattr(p, "voice", v))
        p.quiet.connect(self.mouth.hush)
        self.s_switch.connect(self._switched)
        self.s_update.connect(lambda v: setattr(self, "fresh", v))
        self.s_status.connect(self._status)
        self.s_ready.connect(self._ready)
        self.s_state.connect(self._state)
        self.s_reply.connect(self._reply)
        # by lozanovvv_
        self.s_marks.connect(self.overlay.show_marks)
        self.s_move.connect(self.overlay.cursor_at)
        self.s_click.connect(self.overlay.click_at)
        self.s_ask.connect(self._ask)
        self.s_ask_end.connect(self._ask_end)
        self.s_hotkey.connect(self._toggle)
        self.s_stop.connect(self._stop)
        self.s_talk.connect(self._talk)
        self.s_models.connect(self.panel.set_models)
        self.s_models.connect(self.tray.set_models)
        # by lozanovvv_
        p.talk.connect(self._talk)
        p.stop.connect(self._stop)
        p.mic.connect(self._mic_toggle)
        p.closed.connect(self._hide)
        p.answered.connect(self._answered)
        p.changed.connect(self._setting)
        p.sign_in.connect(self._sign_in)
        self.tray.changed.connect(self._setting)
        self.tray.open_panel.connect(self._show)
        self.tray.write.connect(self._write)
        # by lozanovvv_
        self.tray.show_log.connect(lambda: win.open_file(config.BASE / "downdraft.log"))
        self.tray.sign_in.connect(self._sign_in)
        self.tray.leave.connect(self._quit)

    # --- микрофон и панель ---
    def _show(self):
        self.last_use = time.monotonic()
        self.panel.appear()
        if self.cfg["talk"] == "open":
            self._mic_on()
    # by lozanovvv_

    def _toggle(self):
        if self.panel.isVisible() and (self.ears.listening.is_set()
                                       or self.cfg["talk"] == "button"):
            self._hide()
        else:
            self._show()

    def _hide(self):
        self._stop()
        # by lozanovvv_
        self.ears.close()
        self.panel.hide()
        self.overlay.clear()
        self._look_state()

    def _mic_on(self):
        if self.ears.failed:
            self.panel.say(f"Голос недоступен: {self.ears.failed}. Команды можно печатать.")
            return
        try:
            # by lozanovvv_
            self.ears.open()
        except Exception as e:
            log.warning("microphone: %r", e)
            self.panel.say("Микрофон недоступен. Проверьте настройки системы, Privacy & Security, "
                           "Microphone. Команды можно печатать.")
        self._look_state()

    # --- разговор по кнопке ---
    def _talk(self, down):
        if self.cfg["talk"] != "button":
            # by lozanovvv_
            return
        self.last_use = time.monotonic()
        if down:
            self.mouth.hush()
            if not self.voice_ready:
                self.panel.appear()
                self.panel.say(self.ears.failed or "Голос ещё загружается, подождите.")
                return
            self.talk_from = time.monotonic()
            self.one_phrase = False
            # by lozanovvv_
            self.owed = True
            self.ears.phrase.hold = True
            self.panel.appear()
            self._mic_on()
            self._pace(speaking=True)
        elif self.ears.listening.is_set():
            if time.monotonic() - self.talk_from < 0.35:
                self.one_phrase = True          # нажал и отпустил: ждём одну фразу
                self.ears.phrase.hold = False
                began = self.talk_from
                # by lozanovvv_
                QTimer.singleShot(7000, lambda: self._no_speech(began))
            else:
                self.ears.finish()
                self._look_state()

    def _no_speech(self, began):
        if self.one_phrase and self.talk_from == began and not self.ears.phrase.active:
            self._phrase_over()

    def _phrase_over(self):
        # by lozanovvv_
        self.one_phrase = self.owed = False
        self.ears.close()
        self._look_state()

    def _mic_toggle(self):
        if self.ears.listening.is_set():
            self.ears.close()
            self._look_state()
        else:
            self._mic_on()
    # by lozanovvv_

    def _ready(self):
        self.voice_ready = True
        self._look_state()

    def _look_state(self):
        on = self.ears.listening.is_set()
        state = "ask" if self.asking else "work" if self.brain.busy else \
            "load" if on and not self.voice_ready else "listen" if on else "off"
        self.panel.set_state(state)
        # by lozanovvv_
        self.panel.set_mic(on)
        self._pace()
        self.panel.set_busy(self.brain.busy or self.asking)

    def _pace(self, speaking=False):
        """Частота наблюдения: полная в работе, малая в ожидании, ноль без микрофона."""
        busy = self.brain.busy or self.asking or speaking
        eyes.watcher.set_rate(15 if busy else 3 if self.ears.listening.is_set() else 0)

    def _settled(self):
        # by lozanovvv_
        """Полминуты работы без сбоя: новая версия исправна, прежняя больше не нужна."""
        trial = update.STAGE / "trial"
        if trial.exists():
            shutil.rmtree(update.STAGE, ignore_errors=True)
            self.panel.say(f"Downdraft обновлён до версии {__version__}.")

    def _restart(self):
        """Перезапуск с обновлением, когда человек давно ничего не просил."""
        root = update.ROOT
        if MAC and win.BUNDLE.exists():
            # by lozanovvv_
            args = ["open", "-n", str(win.BUNDLE), "--args", "--wait"]
        else:
            args = [sys.executable, str(root / "Downdraft.pyw"), "--wait"]
        if not self.panel.isVisible():
            args.append("--hidden")
        subprocess.Popen(args, cwd=root)
        self._quit()

    def _idle(self):
        if self.fresh and self.cfg["updates"] and not self.brain.busy and not self.asking \
                and not self.panel.sheet and time.monotonic() - self.last_use > 600:
            # by lozanovvv_
            self.fresh = ""
            self._restart()
            return
        limit = self.cfg["mic_idle_minutes"] * 60
        if self.brain.busy or self.asking:
            self.last_use = time.monotonic()
        elif self.ears.listening.is_set() and time.monotonic() - self.last_use > limit:
            self._hide()

    def _status(self, text):
        # by lozanovvv_
        """Модель речи грузится молча, текст нужен только при первой долгой загрузке."""
        if text.startswith("Загружаю"):
            QTimer.singleShot(12_000, lambda: self.voice_ready or self.ears.failed
                              or self.panel.say(text, about_settings=True))
        else:
            self.panel.say(text, about_settings=True)

    # --- команды ---
    def _partial(self, text, kind):
        """Фраза ещё звучит. Начинаем то, что уже ясно."""
        # by lozanovvv_
        if self.asking or not (self.ears.listening.is_set() or self.owed):
            return
        self.last_use = time.monotonic()
        self._pace(speaking=True)
        short = fast.normal(text)
        if fast.STOP.match(short):
            self._stop()
            self.handled = short
            return
        if self.brain.busy:
            # by lozanovvv_
            return
        words = text.split()
        if kind == "pause":
            if fast.tap(text):          # «нажми Т… и напиши»: лишняя буква попала бы в чат
                return
            action = fast.plan(text)
            if action:
                self.handled = short
                threading.Thread(target=self._quick, args=(action,), daemon=True).start()
            elif len(words) > 1:
                # by lozanovvv_
                self.brain.hear(text, "pause")
            return
        # начало считаем надёжным, когда два варианта подряд совпали
        n = 0
        while n < min(len(words), len(self.words)) and \
                fast.normal(words[n]) == fast.normal(self.words[n]):
            n += 1
        self.words = words
        if n >= 3:
            self.brain.hear(" ".join(words[:n]), "mid")
    # by lozanovvv_

    def _heard(self, text):
        self.words = []
        QTimer.singleShot(400, self._pace)
        done, self.handled = self.handled, ""
        wanted = self.ears.listening.is_set() or self.owed
        if self.cfg["talk"] == "button":
            if self.one_phrase:
                self._phrase_over()
            self.owed = self.ears.listening.is_set()
        # by lozanovvv_
        if self.brain.awaiting:
            self.brain.hear(text, "final")
        elif text and wanted and fast.normal(text) != done:
            self._command(text)

    def _write(self):
        """Запасной путь без микрофона: окно ввода по запросу из трея."""
        text, ok = QInputDialog.getText(None, "Downdraft", tr("Что сделать?"))
        if ok and text.strip():
            self._command(text.strip())
    # by lozanovvv_

    def _command(self, text):
        self.last_use = time.monotonic()
        self.mouth.hush()
        short = fast.normal(text)
        if self.asking and (fast.YES.match(short) or fast.NO.match(short)):
            self._answered(bool(fast.YES.match(short)))
            return
        if fast.STOP.match(short):
            self._stop()
            # by lozanovvv_
            return
        self.overlay.clear()
        if self.asking:             # новые слова вместо ответа: это не «да»
            self._ask_cancel()
        self.mouth.warm()
        action = None if self.brain.busy else fast.plan(text)
        if action:
            threading.Thread(target=self._quick, args=(action,), daemon=True).start()
        else:
            self.brain.hear(text, "final")
    # by lozanovvv_

    def _quick(self, action):
        try:
            action()
        except Exception as e:
            log.info("fast command failed: %r", e)
            self.s_reply.emit(f"Не выполнено: {e}", True)

    def _stop(self):
        self.mouth.hush()
        # by lozanovvv_
        self.brain.stop()
        self._ask_cancel()
        self.overlay.clear()
        QTimer.singleShot(300, self._look_state)

    # --- Клод ---
    def _state(self, state, text):
        if state == "error":
            self.panel.say(text)
            self.panel.appear()
            # by lozanovvv_
            self.mouth.say(text)
        self._look_state()

    def _reply(self, text, final):
        self.last_use = time.monotonic()
        self.panel.say(text)
        if not final or text != self.told:      # ранний ответ второй раз не звучит
            self.mouth.say(text)
        self.told = "" if final else text

    # by lozanovvv_
    # --- подтверждение ---
    def _confirm(self, question):
        """Вызывается из потока рук и ждёт ответа до двух минут."""
        self.answer = False
        self.answer_ready.clear()
        self.s_ask.emit(question)
        end = time.monotonic() + 120
        while not self.answer_ready.wait(0.05):
            if self.hands.cancel.is_set() or time.monotonic() > end:
                break
        # by lozanovvv_
        ok = self.answer and not self.hands.cancel.is_set()
        self.s_ask_end.emit()
        return ok

    def _ask(self, question):
        self.asking = True
        self.panel.ask(question)
        self.mouth.say(question)
        self.panel.appear()
        self._look_state()
    # by lozanovvv_

    def _answered(self, ok):
        self.mouth.hush()
        if self.asking:
            self.answer = ok
            self.answer_ready.set()

    def _ask_cancel(self):
        self.answer = False
        self.answer_ready.set()
    # by lozanovvv_

    def _ask_end(self):
        self.asking = False
        self.panel.end_ask()
        self._look_state()

    # --- настройки ---
    def _allow_all(self, on):
        """Включается только после ясного «да» человека."""
        if on:
            # by lozanovvv_
            box = QMessageBox(QMessageBox.Warning, "Downdraft",
                              tr("Агент перестанет спрашивать перед отправкой, удалением, "
                              "установкой и выдачей доступа. Ошибка распознавания тоже будет "
                              "выполнена сразу.\n\nОплату он по-прежнему подтверждает, "
                              "пароли не вводит.\n\nВключить «Всё разрешать»?"))
            yes = box.addButton(tr("Включить"), QMessageBox.AcceptRole)
            box.setDefaultButton(box.addButton(tr("Отмена"), QMessageBox.RejectRole))
            box.setWindowFlag(Qt.WindowStaysOnTopHint)
            box.exec()
            on = box.clickedButton() is yes
        # by lozanovvv_
        self.cfg["allow_all"] = self.panel.free = on
        self.cfg.save()
        self._shown()

    def _shown(self):
        """Трей и плашка настроек показывают одно и то же."""
        self.tray.sync()
        if self.panel.sheet:
            self.panel.fill()
        self.panel.update()
    # by lozanovvv_

    def _switched(self, text):
        """Лимит кончился, работу подхватил запасной ИИ."""
        self.panel.say(text)
        self.mouth.say(text)

    def _ask_key(self, name):
        """Ключ вводит человек в отдельном окне. В журнал и в файлы он не попадает."""
        if not name:
            return True                 # вход по подписке
        # by lozanovvv_
        site = SITES[name]
        if not site["page"] or keys.get(name):
            return True
        webbrowser.open(site["page"])
        about = "Снимки экрана будут уходить в этот сервис. " + (
            "Запросы оплачиваются\nс вашего баланса в нём, поставьте там лимит расходов."
            if site.get("paid") else
            "На бесплатных условиях он может\nиспользовать их для улучшения своих продуктов.")
        value, ok = QInputDialog.getText(
            None, "Downdraft", tr(f"Ключ {site['title']}. Страница, где он создаётся, открыта в "
                                  # by lozanovvv_
                                  f"браузере.\n\n{about}"), QLineEdit.Password)
        if ok and value.strip():
            keys.put(name, value.strip())
            return True
        return False

    def _backup(self, name):
        """Включает или убирает запасной ИИ."""
        spare = list(self.cfg["backup"])
        if name in spare:
            # by lozanovvv_
            spare.remove(name)
        else:
            if not self._ask_key(key_site(self.cfg, name)):
                self._shown()
                return
            spare.append(name)
            threading.Thread(target=self._prepare, args=(name,), daemon=True).start()
        self.cfg["backup"] = spare
        self.cfg.save()
        self._shown()
    # by lozanovvv_

    def _prepare(self, name):
        try:
            if not self._ready_to_run(name):
                self.s_status.emit(f"Скачиваю {TITLES[name]}. Это займёт несколько минут.")
                setup.install(name)
                self.s_status.emit(f"{TITLES[name]} установлен. Для входа выберите его в "
                                   "строке «Мозг» и нажмите «Войти».")
        except Exception as e:
            log.exception("install %s", name)
            # by lozanovvv_
            self.s_state.emit("error", f"Не удалось установить {TITLES[name]}: {e}")

    def _setting(self, key, value):
        if key == "backup":
            self._backup(value)
            return
        if key == "engine" and not self._ask_key(key_site(self.cfg, value)) \
                or key.endswith("_access") and value == "api" and not self._ask_key(
                    {"claude_access": "anthropic", "codex_access": "openai"}[key]):
            self._shown()
            # by lozanovvv_
            return
        if key == "allow_all":
            self._allow_all(value)
            return
        self.cfg[key] = value
        self.cfg.save()
        self._shown()
        if key.endswith("_access"):
            if key == self.cfg["engine"] + "_access":
                threading.Thread(target=self._switch, args=(self.cfg["engine"],),
                                 # by lozanovvv_
                                 daemon=True).start()
        elif key == "engine":
            threading.Thread(target=self._switch, args=(value,), daemon=True).start()
        elif key == "talk":
            self.panel.by_button = value == "button"
            self.one_phrase = self.owed = self.ears.phrase.hold = False
            self.ears.close()
            if value == "open" and self.panel.isVisible():
                self._mic_on()
            self._look_state()
            # by lozanovvv_
            if value == "button":
                self.panel.appear()
                self.panel.say(f"Говорить по кнопке: {ui.key_name(self.cfg['talk_key'])} или кружок. "
                               "Держите, пока говорите, или нажмите один раз на одну фразу.",
                               about_settings=True)
        elif key == "on_stream":
            self._stream()
        elif key in ("mode", "think"):
            self.brain.reload()
        elif key == "hearing":
            # by lozanovvv_
            self.ears.retune()
        elif key == "interface":
            words.now = value
            self.panel.retitle()
            self.tray.retitle()
            self._shown()
        elif key == "updates":
            self.updater.now.set()
        elif key == "voice":
            self.mouth.choose()
        # by lozanovvv_
        elif key == "autostart":
            config.set_autostart(value)
        elif key == "microphone" and self.ears.listening.is_set():
            self.ears.close()
            self._mic_on()

    def _stream(self):
        for w in (self.panel, self.overlay):
            ui.on_stream(w, self.cfg["on_stream"])

    # by lozanovvv_
    def _sign_in(self):
        self.panel.appear()
        name = key_site(self.cfg, self.cfg["engine"])
        if name:                    # здесь вход это ключ: спрашиваем новый
            keys.drop(name)
            if self._ask_key(name):
                self.brain.login()
            return
        self.panel.say("Открываю вход в браузере. Подтвердите его под своим аккаунтом.")
        self.brain.login()
    # by lozanovvv_

    def _ready_to_run(self, name):
        """Codex по ключу работает напрямую, его программа не нужна."""
        return name == "codex" and self.cfg["codex_access"] == "api" or setup.installed(name)

    def _switch(self, engine):
        """Новый «мозг»: при первом выборе его нужно скачать."""
        name = TITLES[engine]
        try:
            if not self._ready_to_run(engine):
                # by lozanovvv_
                self.s_status.emit(f"Скачиваю {name}. Это займёт несколько минут.")
                setup.install(engine)
            self.s_status.emit(f"Теперь думает {name}.")
        except Exception as e:
            log.exception("install %s", engine)
            self.s_state.emit("error", f"Не удалось установить {name}: {e}")
            return
        self.brain.reload()

    def _quit(self):
        # by lozanovvv_
        self.brain.stop()
        self.ears.close()
        self.tray.hide()
        QTimer.singleShot(200, QApplication.quit)


def main():
    config.setup_logging()
    win.dpi_aware()
    quiet_children()
    # by lozanovvv_
    config.Config()             # язык программы нужен уже для первого сообщения
    lock = win.alone()
    if lock is None:
        win.alert(tr("Downdraft уже запущен. Значок находится "
                  + ("в строке меню." if MAC else "в трее.")))
        return 0
    qt = QApplication(sys.argv)
    qt.setApplicationName("Downdraft")
    qt.setWindowIcon(ui.icon())
    qt.setQuitOnLastWindowClosed(False)
    # by lozanovvv_
    if MAC:
        win.no_dock_icon()
        missing = win.permissions()
        if missing:
            log.warning("missing permissions: %s", missing)
    app = App(hidden="--hidden" in sys.argv)
    code = qt.exec()
    del app, lock
    return code
