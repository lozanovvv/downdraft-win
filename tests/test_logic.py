"""Проверка логики без Windows и микрофона: python -m pytest tests"""
import sys
import types
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
# настоящие окна и клавиши в тестах не трогаем ни на одной системе
# by lozanovvv_
fake = types.ModuleType("downdraft.win")
fake.Window = types.SimpleNamespace
fake.pressed = []
fake.press = fake.pressed.append
fake.yield_focus = lambda: None
fake.guarded = lambda: False
fake.find_app = lambda n: ("Discord", "id") if n == "discord" else None
fake.open_target = lambda n: n
fake.MAGIC = 1
fake.CMD, fake.DEAF = "ctrl", "глухо"
# by lozanovvv_
fake.set_autostart = lambda on: None
sys.modules["downdraft.win"] = fake
import downdraft  # noqa: E402
downdraft.win = fake
from downdraft import ears, eyes, fast, safety  # noqa: E402


def view(exe="chrome.exe", title="Shop", elements=()):
    return eyes.View(b"", (1366, 768), (1920, 0, 3840, 2159),
                     types.SimpleNamespace(title=title), exe, list(elements))
# by lozanovvv_


def test_coordinates_on_second_4k_monitor():
    v = view()
    x, y = v.to_screen(683, 384)
    assert abs(x - 3840) < 3 and abs(y - 1079) < 3
    assert v.to_image(x, y) == (683, 384)
    assert v.to_screen(99999, 99999) == (1920 + 3839, 2158)


# by lozanovvv_
@pytest.mark.parametrize("name,label", [
    ("Оплатить 500 ₽", "оплату"), ("Buy now", "оплату"), ("Delete server", "удаление"),
    ("Отправить", "отправку"), ("Установить", "доступ или установку"), ("Настройки", None),
    ("Перевести страницу", None), ("Payload viewer", None)])
def test_risky_buttons(name, label):
    v = view(elements=[eyes.Element(1, "Button", name, (1920, 0, 2020, 50))])
    assert safety.risk_of({"do": "click", "id": 1}, v) == label
    assert safety.risk_of({"do": "click", "x": 5, "y": 5}, v) == label


# by lozanovvv_
def test_enter_sends_only_in_chats():
    enter = {"do": "key", "keys": "Enter"}
    assert safety.risk_of(enter, view("discord.exe", "general")) == "отправку"
    assert safety.risk_of(enter, view()) is None
    assert safety.risk_of({"do": "key", "keys": "delete"}, view("explorer.exe")) == "удаление"


def test_fast_commands():
    assert fast.run("Открой Discord.")
    assert fast.run("Открой ютуб")
    # by lozanovvv_
    assert fast.run("Сделай громче!") and fake.pressed
    assert fast.run("Открой Discord и напиши Илье привет") is False
    assert fast.run("Открой неизвестное") is False
    for t in ("Стоп.", "стоп стоп", "Stop!"):
        assert fast.STOP.match(fast.normal(t))
    assert fast.YES.match(fast.normal("Да, подтверждаю."))
    assert fast.NO.match(fast.normal("Нет, не надо"))
    assert not fast.YES.match(fast.normal("да, но сначала поменяй текст"))
    assert not fast.STOP.match(fast.normal("стоп кран поставь"))

# by lozanovvv_

def test_phrase_ends_after_silence():
    rng = np.random.default_rng(1)
    p, events = ears.Phrase(), []
    quiet = [rng.normal(0, .002, 480).astype("f4") for _ in range(40)]
    loud = [rng.normal(0, .08, 480).astype("f4") for _ in range(30)]
    for b in quiet + loud + quiet[:12] + loud + quiet:
        e = p.feed(b)
        events.append(e)
        if e == "end":
            # by lozanovvv_
            assert p.silent == ears.FINISH and len(p.audio()) > 60 * 480
            p.reset()
    assert events.count("start") == 1 and events.count("end") == 1
    assert events.count("pause") == 2


def test_ghost_phrases_are_dropped():
    assert ears.GHOSTS.search("Субтитры сделал DimaTorzok")
    assert not ears.GHOSTS.search("Открой субтракт и включи звук") 

# by lozanovvv_

def test_steps_run_before_the_call_is_complete():
    import json
    import threading
    from downdraft.brain import Feed
    steps = [{"do": "type", "text": 'скобка } и "кавычка" ]'}, {"do": "key", "keys": "enter"},
             {"do": "wait"}]
    raw, f, seen = json.dumps({"steps": steps, "done": True}, ensure_ascii=False), Feed(threading.Event()), []
    for ch in raw:
        f.write(ch)
        # by lozanovvv_
        seen.append(f.count)
    assert seen.index(1) < len(raw) * 0.6 and f.count == 3
    f.finish(steps)
    assert list(f) == steps
    late = Feed(threading.Event())
    late.finish(steps)
    assert list(late) == steps


def test_only_reversible_steps_before_the_sentence_ends():
    # by lozanovvv_
    assert safety.harmless({"do": "open", "name": "x"}, "mid")
    assert not safety.harmless({"do": "type", "text": "x"}, "mid")
    assert not safety.harmless({"do": "key", "keys": "Enter"}, "mid")
    assert safety.harmless({"do": "type", "text": "x"}, "pause")


def test_turn_tells_only_what_is_new():
    import asyncio
    from downdraft.brain import Turn

    # by lozanovvv_
    async def go():
        t = Turn("открой блокнот", "mid")
        t.finish("Открой блокнот и напиши привет.")
        assert "напиши привет" in await t.news()
        assert await t.news() == ""
        t.extra.append("жирным")
        assert "жирным" in await t.news()
        t = Turn("открой блокнот", "pause")
        t.finish("Открой блокнот.")
        assert await t.news() == ""
        # by lozanovvv_
        t = Turn("открой блокнот", "final")
        assert await t.news() == ""
    asyncio.run(go())


def test_watcher_sees_changes_but_not_a_blinking_caret():
    from PIL import Image, ImageDraw
    a = Image.new("RGB", (2560, 1440), "white")
    b, c = a.copy(), a.copy()
    ImageDraw.Draw(b).rectangle((300, 300, 302, 324), fill="black")
    # by lozanovvv_
    ImageDraw.Draw(c).rectangle((300, 300, 900, 700), fill="gray")
    d = a.copy()
    ImageDraw.Draw(d).rectangle((300, 300, 360, 318), fill="gray")
    a_, d = eyes.thumb(a), eyes.thumb(d)
    assert eyes.difference(a_, d) > eyes.NOTICE
    a, b, c = map(eyes.thumb, (a, b, c))
    assert eyes.difference(a, b) <= eyes.NOTICE
    assert eyes.difference(a, c) > 0.05
    assert eyes.difference(a, None) == 1.0

# by lozanovvv_

def test_codex_model_follows_the_mode():
    from downdraft.codex_engine import choose
    def m(name, **k):
        return {"model": name, "supportedReasoningEfforts": [
            {"reasoningEffort": e} for e in ("low", "medium", "high")], **k}
    models = [m("gpt-6.3-astra", isDefault=True), m("gpt-6.1-terra"), m("gpt-6-luna"),
              m("gpt-5.6-terra")]
    assert choose(models, "normal") == ("gpt-6.1-terra", "low")
    assert choose(models, "fast") == ("gpt-6-luna", "low")
    # by lozanovvv_
    assert choose(models, "smart") == ("gpt-6.3-astra", "medium")
    assert choose([m("new", isDefault=True)], "normal")[0] == "new"
    assert choose([], "normal") == (None, None)
    assert choose(models, "normal", "deep") == ("gpt-6.1-terra", "high")
    assert choose(models, "smart", "off") == ("gpt-6.3-astra", "low")


def test_own_indicator_is_not_a_screen_change():
    from PIL import Image, ImageDraw
    a = Image.new("RGB", (2560, 1440), "white")
    # by lozanovvv_
    b = a.copy()
    ImageDraw.Draw(b).ellipse((1258, 10, 1302, 54), fill="red")
    mon = (0, 0, 2560, 1440)
    assert eyes.difference(eyes.thumb(a, mon), eyes.thumb(b, mon)) > eyes.NOTICE
    eyes.own["panel"] = (1232, 0, 1328, 84)
    try:
        assert eyes.difference(eyes.thumb(a, mon), eyes.thumb(b, mon)) == 0
    finally:
        eyes.own.clear()

# by lozanovvv_

def test_allow_all_still_asks_before_paying():
    v = view(elements=[eyes.Element(1, "Button", "Оплатить 500 ₽", (1920, 0, 2020, 50)),
                       eyes.Element(2, "Button", "Удалить", (1920, 60, 2020, 90))])
    pay = safety.risk_of({"do": "click", "id": 1, "risk": "send"}, v)
    assert pay == safety.PAY and safety.needs_yes(pay, True)
    cut = safety.risk_of({"do": "click", "id": 2}, v)
    assert safety.needs_yes(cut, False) and not safety.needs_yes(cut, True)
    assert not safety.needs_yes(None, False)

# by lozanovvv_

def test_held_button_ignores_pauses():
    p = ears.Phrase()
    p.hold = True
    rng = np.random.default_rng(1)
    quiet = [rng.normal(0, .002, 480).astype("f4") for _ in range(60)]
    loud = [rng.normal(0, .08, 480).astype("f4") for _ in range(20)]
    events = [p.feed(b) for b in quiet[:30] + loud + quiet + loud]
    assert "end" not in events and events.count("start") == 1

# by lozanovvv_

def test_settings_open_under_the_arrow(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from downdraft import config, ui
    qt = QApplication.instance() or QApplication([])
    cfg = dict(config.DEFAULTS)
    p = ui.Panel()
    p.settings(cfg, [(3, "Headset")])
    # by lozanovvv_
    got = []
    p.changed.connect(lambda k, v: (got.append((k, v)), cfg.update({k: v})))
    titles = lambda: [r.title for r in p.rows]
    press = lambda name: next(r for r in p.rows if r.title == name).click()
    p.b_close.click()
    assert p.sheet == "main" and "Кнопка разговора" not in titles()
    press("Разговор")
    assert p.sheet == "talk"
    press("Говорить по кнопке")
    assert p.sheet == "main" and "Кнопка разговора" in titles()
    # by lozanovvv_
    press("Ещё")
    press("Микрофон")
    press("Headset")
    assert p.sheet == "more"                # выбор возвращает туда, где был
    press("Видно на демонстрации экрана")
    assert got == [("talk", "button"), ("microphone", 3), ("on_stream", False)]
    p.b_close.click()
    press("Модель")
    p.b_close.click()                       # «Назад» ничего не меняет
    assert p.sheet == "main" and len(got) == 3
    # by lozanovvv_
    p.say("Пояснение", about_settings=True)
    assert p.sheet == "main" and p.note
    p.ask("Подтвердите отправку")           # вопрос важнее настроек
    assert p.sheet is None and p.opened and not p.rows
    qt.processEvents()


@pytest.mark.parametrize("text,want", [
    ("Нажми T.", ("t", 1)), ("нажми т", ("t", 1)), ("Нажми клавишу «тэ»", ("t", 1)),
    ("Нажми F5", ("f5", 1)), ("нажми ф 5", ("f5", 1)), ("нажми пробел два раза", ("space", 2)),
    # by lozanovvv_
    ("press the key B twice", ("b", 2)), ("нажми 5", ("5", 1)),
    ("Нажми Enter", None), ("нажми delete", None), ("нажми на кнопку отправить", None),
    ("нажми т и напиши привет", None), ("нажми alt f4", None), ("нажми ок", None)])
def test_one_key_by_voice(text, want):
    assert fast.tap(text) == want


def test_held_key_is_released_when_stopped():
    from contextlib import contextmanager

    # by lozanovvv_
    from downdraft import hands, win
    seen = []

    @contextmanager
    def held(keys):
        seen.append("down " + keys)
        try:
            yield
        finally:
            seen.append("up " + keys)
    # by lozanovvv_

    old = getattr(win, "held", None), win.foreground if hasattr(win, "foreground") else None
    win.held, win.foreground = held, lambda: None
    try:
        h = hands.Hands({"pace": "normal"}, lambda q: True)
        h.batch_start = 0.0
        assert h._do({"do": "key", "keys": "w", "seconds": 0.05}) == "held w"
        h.cancel.set()
        h._check = lambda n=[0]: n.__setitem__(0, n[0] + 1) or (
            (_ for _ in ()).throw(hands.Stopped()) if n[0] > 1 else None)
        # by lozanovvv_
        with pytest.raises(hands.Stopped):
            h._do({"do": "key", "keys": "w", "seconds": 9})
        assert seen == ["down w", "up w"] * 2
    finally:
        win.held, win.foreground = old


def test_hint_is_not_taken_for_speech():
    assert ears.is_ghost("Открой Discord, Chrome, YouTube, Steam")
    assert ears.is_ghost("Субтитры сделал DimaTorzok")
    # by lozanovvv_
    assert not ears.is_ghost("Открой Discord")
    assert not ears.is_ghost("Открой Discord и напиши Илье")


def test_language_and_text_take_one_pass():
    r = ears.Recognizer({"language": "auto", "hearing": "exact"}, print)
    r.gpu, asked, probs = True, [], {"ru": 0.9, "en": 0.05}
    said = {"ru": ("опен стим", -0.9), "en": ("open Steam", -0.2)}

    def start(audio, language, beam_size, **k):
        # by lozanovvv_
        lang = language or max(probs, key=probs.get)
        asked.append((language, beam_size))
        text, sure = said.get(lang, ("?", -1))
        return ([types.SimpleNamespace(text=text, avg_logprob=sure, no_speech_prob=0)],
                types.SimpleNamespace(language=lang, all_language_probs=list(probs.items())))
    r.model = types.SimpleNamespace(transcribe=start)
    assert r.text(None) == "опен стим" and asked == [(None, 5)]
    asked.clear()
    probs["en"] = 0.5                       # язык неясен: берём более уверенный вариант
    assert r.text(None) == "open Steam" and asked == [(None, 5), ("en", 5)]
    # by lozanovvv_
    asked.clear()
    r.cfg["hearing"] = "fast"
    assert r.text(None) == "опен стим" and asked == [(None, 3)]
    asked.clear()
    probs["uk"] = 0.95                      # приняли русский за украинский
    assert r.text(None) == "опен стим" and asked == [(None, 3), ("ru", 3)]


def test_voice_reads_only_what_makes_sense():
    from downdraft.mouth import clean, is_english
    # by lozanovvv_
    assert clean("**Готово**, см. https://a.b/c?d=1 «Файл» 🚀") == "Готово, см. ссылка Файл"
    assert clean("—") == "" and clean("🚀") == ""
    long = clean("Первое предложение. " * 40)
    assert len(long) <= 400 and long.endswith(".")
    assert is_english("Done, mail is open.") and not is_english("Готово, Telegram открыт.")


def test_voice_can_be_cut_and_mutes_the_microphone(monkeypatch):
    import threading
    import time
    # by lozanovvv_

    from downdraft.mouth import Mouth
    wrote, gate = [], threading.Event()

    class Out:
        def __init__(self, **k):
            wrote.append("open")

        def start(self):
            pass
        # by lozanovvv_

        def write(self, part):
            wrote.append(m.deaf())
            gate.set()
            time.sleep(0.01)

        def abort(self):
            wrote.append("abort")

        def stop(self):
            # by lozanovvv_
            wrote.append("stop")

        def close(self):
            pass
    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(OutputStream=Out))
    cfg, talking = {"voice": "eugene"}, [False]
    m = Mouth(cfg, lambda v: None, print, lambda: talking[0])
    m.prepare = lambda: None
    m._sound = lambda text: iter([(22050, np.ones(1024 * 200, "f4"))])
    m.start()
    # by lozanovvv_
    m.say("Длинный ответ")
    assert gate.wait(2)
    m.hush()
    time.sleep(0.1)
    assert wrote[1] is True and wrote[-1] == "abort" and not m.sounding and m.deaf()
    time.sleep(0.25)
    assert not m.deaf()
    wrote.clear()
    talking[0] = True                       # человек говорит: не перебиваем
    m.say("Ответ")
    # by lozanovvv_
    time.sleep(0.05)
    talking[0], cfg["voice"] = False, "off"
    m.say("Ответ")
    time.sleep(0.05)
    assert wrote == []


class FakeEngine:
    """Отвечает по сценарию: список пар (ответ, ошибка)."""

    # by lozanovvv_
    def __init__(self, brain, name, plan):
        self.brain, self.name, self.plan, self.heard = brain, name, plan, []

    async def connect(self):
        if self.plan == "down":
            raise RuntimeError("login required")

    async def close(self):
        pass

    # by lozanovvv_
    async def exchange(self, content, gen, started):
        self.heard.append(content[-1]["text"])
        step = self.plan.pop(0)
        if step == "act":
            await self.brain.call("act", {"steps": [{"do": "key", "keys": "t"}]})
            step = self.plan.pop(0)
        return step

    def explain(self, e):
        return f"Лимит {self.name} исчерпан. Подробности." if "limit" in e else ""
# by lozanovvv_


def make_brain(plans, backup):
    from downdraft import brain
    seen = {"reply": [], "switch": [], "error": []}
    shot = types.SimpleNamespace(blocks=lambda: [], small=None, image=b"", elements=[],
                                 text=lambda: "screen")
    hands = types.SimpleNamespace(
        pages=[], tidy=lambda: 0,
        look=lambda: shot, cancel=__import__("threading").Event(), speaking="",
        # by lozanovvv_
        steer=__import__("threading").Event(), run=lambda feed: (list(feed), ("1. pressed t", shot))[1])
    b = brain.Brain({"engine": "claude", "claude_access": "plan", "backup": backup, "mode": "normal", "think": "auto"},
                    hands, lambda s, t: s == "error" and seen["error"].append(t),
                    lambda t, f: seen["reply"].append(t), None,
                    on_switch=seen["switch"].append)
    made = {}

    def engine(name=None):
        name = name or b._awake()[0]
        b.engine = made.setdefault(name, FakeEngine(b, name, plans[name]))
        # by lozanovvv_
        return b.engine
    b._engine = engine

    def ask(text="открой чат"):
        import asyncio

        async def go():
            b.loop, b.queue = asyncio.get_running_loop(), asyncio.Queue()
            if not b.ready:
                await b._connect()
            # by lozanovvv_
            b.turn = brain.Turn(text, "final")
            await b._task(b.turn, b.generation)
        asyncio.run(go())
    return b, made, seen, ask


def test_next_ai_takes_over_when_the_limit_ends():
    b, made, seen, ask = make_brain({
        "claude": ["act", ("", "usage limit reached")], "codex": [("Чат открыт.", None)] * 2,
        "gemini": []}, ["codex", "gemini"])
    # by lozanovvv_
    ask()
    assert seen["reply"] == ["Чат открыт."] and not seen["error"]
    assert seen["switch"] == ["Лимит claude исчерпан. Продолжает Codex."]
    note = made["codex"].heard[0]
    assert "открой чат" in note and "pressed t" in note and "Never repeat" in note
    assert b._awake() == ["codex", "gemini"]
    ask("ещё раз")                          # следующая просьба сразу идёт запасному
    assert len(made["claude"].heard) == 1 and seen["reply"] == ["Чат открыт."] * 2
    b.resting["claude"] = 0                 # лимит обновился
    assert b._awake()[0] == "claude"
# by lozanovvv_


def test_unavailable_spare_is_skipped_and_last_error_is_shown():
    b, made, seen, ask = make_brain({
        "claude": [("", "429 rate limit")], "codex": "down", "gemini": [("Готово.", None)]},
        ["codex", "gemini"])
    ask()
    assert seen["reply"] == ["Готово."] and b.engine.name == "gemini"
    b, made, seen, ask = make_brain({"claude": [("", "usage limit")]}, [])
    ask()
    # by lozanovvv_
    assert seen["error"] == ["Лимит claude исчерпан. Подробности."] and not seen["switch"]
    b, made, seen, ask = make_brain({"claude": [("", "max_turns limit")], "codex": []}, ["codex"])
    ask()
    assert not seen["switch"]               # ошибка самой задачи ИИ не меняет


def test_free_models_only():
    from downdraft.api_engine import choose
    g = [{"id": f"models/gemini-{n}"} for n in (
        "2.5-flash", "3.8-flash", "3.5-flash-lite", "3.8-live", "3.1-pro-preview",
        # by lozanovvv_
        "3.8-flash-tts", "2.5-flash-image")]
    assert choose("gemini", g, "normal") == "gemini-3.8-flash"
    assert choose("gemini", g, "fast") == "gemini-3.5-flash-lite"

    def m(name, *inputs, tools=True):
        return {"id": name, "architecture": {"input_modalities": list(inputs)},
                "supported_parameters": ["tools"] if tools else []}
    r = [m("big/paid-large", "image"), m("a/text:free", "text"), m("b/x:free", "image", tools=False)]
    assert choose("openrouter", r, "smart") is None
    r.append(m("google/gemma-4-31b-it:free", "text", "image"))
    # by lozanovvv_
    assert choose("openrouter", r, "smart") == "google/gemma-4-31b-it:free"


def test_api_engine_runs_tools(monkeypatch):
    import asyncio
    import base64
    import io
    import json

    import httpx
    # by lozanovvv_
    from PIL import Image

    from downdraft import api_engine
    pic = io.BytesIO()
    Image.new("RGB", (8, 8)).save(pic, "WEBP")
    raw = base64.b64encode(pic.getvalue()).decode()
    sent, answers = [], [
        {"role": "assistant", "content": None, "extra_content": {"sign": "x"}, "tool_calls": [
            {"id": "1", "type": "function", "function": {
                "name": "look", "arguments": "{}"}}]},
        # by lozanovvv_
        {"role": "assistant", "content": "Вижу рабочий стол."}]

    def serve(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "models/gemini-3.8-flash"}]})
        body = json.loads(request.content)
        if "reasoning_effort" in body:
            return httpx.Response(400, text="reasoning not supported")
        sent.append(body)
        return httpx.Response(200, json={"choices": [{"message": answers[len(sent) - 1]}]})
    # by lozanovvv_
    client = httpx.AsyncClient
    monkeypatch.setattr(api_engine.keys, "get", lambda n: "k")
    monkeypatch.setattr(api_engine.httpx, "AsyncClient",
                        lambda **k: client(transport=httpx.MockTransport(serve), **k))

    async def call(name, args):
        return {"content": [{"type": "image", "data": raw, "mimeType": "image/webp"},
                            {"type": "text", "text": "screen"}]}
    b = types.SimpleNamespace(cfg={"mode": "normal", "think": "auto"}, feeds=[], finished="",
                              generation=0, turn=None, call=call, on_models=lambda n: None)
    # by lozanovvv_

    async def go():
        e = api_engine.ApiEngine(b, "gemini")
        await e.connect()
        return await e.exchange([{"type": "image", "source": {"data": raw}},
                                 {"type": "text", "text": "что на экране"}], 0, 0.0)
    assert asyncio.run(go()) == ("Вижу рабочий стол.", None)
    talk = sent[1]["messages"]
    assert [m["role"] for m in talk] == ["system", "user", "assistant", "tool", "user"]
    assert talk[2]["extra_content"] == {"sign": "x"} and talk[3]["content"] == "screen"
    # by lozanovvv_
    assert talk[1]["content"][0]["type"] == "text"          # старый снимок убран
    assert talk[4]["content"][0]["type"] == "image_url"


def test_every_label_has_an_english_name():
    from downdraft import ui, words
    from downdraft.words import tr
    old, words.now = words.now, "en"
    try:
        shown = [t for _, title, options in ui.CHOICES for t in (title, *(o for _, o in options))]
        # by lozanovvv_
        for text in [*shown, *(t for _, t in ui.SWITCHES), "Подтвердите отправку: Hello",
                     "Лимит Codex исчерпан. Продолжает Gemini.", "Обычная, Sonnet",
                     "Скачиваю русский голос, около 270 МБ. Один раз.",
                     "Нет входа в Claude. Стрелочка у кружка, «Войти».",
                     "Нет связи с Codex. Проверьте интернет и VPN.",
                     "Не выполнено: программа «Foo» не найдена в меню «Пуск»"]:
            assert not __import__("re").search("[а-яё]", tr(text), 2), (text, tr(text))
        assert tr("Подтвердите отправку: Hello") == "Confirm sending: Hello"
        assert tr("Письмо Илье открыто.") == "Письмо Илье открыто."     # ответ ИИ не трогаем
    finally:
        # by lozanovvv_
        words.now = old


def make_release(tag, version=None, spoil=False):
    import hashlib
    import io
    import json
    import zipfile

    from downdraft import update
    # by lozanovvv_
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("downdraft/__init__.py", f'__version__ = "{version or tag[1:]}"\n')
        z.writestr("requirements.txt", "same")
        z.writestr("Downdraft.pyw", "new")
    data = buf.getvalue()
    url = f"https://github.com/{update.REPO}/releases/download/{tag}/{update.ASSET}"
    digest = "sha256:" + ("0" * 64 if spoil else hashlib.sha256(data).hexdigest())
    about = json.dumps({"tag_name": tag, "assets": [
        {"name": update.ASSET, "browser_download_url": url, "digest": digest}]}).encode()
    # by lozanovvv_
    return lambda u: about if u == update.API else data


def test_update_is_checked_before_it_is_used(tmp_path):
    from downdraft import update
    stage = tmp_path / "update"
    assert update.check(stage, make_release("v0.0.1")) == "" and not stage.exists()
    with pytest.raises(RuntimeError):
        update.check(stage, make_release("v99.0.0", spoil=True))
    with pytest.raises(RuntimeError):
        # by lozanovvv_
        update.check(stage, make_release("v99.0.0", version="1.0.0"))
    assert not (stage / "ready").exists()
    assert update.check(stage, make_release("v99.0.0")) == "99.0.0"
    assert (stage / "ready").read_text() == "99.0.0"


def test_update_replaces_files_and_can_go_back(tmp_path):
    import importlib.machinery
    import importlib.util

    # by lozanovvv_
    from downdraft import update
    path = Path(__file__).parent.parent / "Downdraft.pyw"
    loader = importlib.machinery.SourceFileLoader("starter", str(path))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("starter", loader))
    loader.exec_module(m)
    m.ROOT, m.STAGE = tmp_path, tmp_path / "update"
    (tmp_path / "downdraft").mkdir()
    (tmp_path / "downdraft/__init__.py").write_text("old")
    (tmp_path / "requirements.txt").write_text("same")
    (tmp_path / "Downdraft.pyw").write_text("old")
    # by lozanovvv_
    (tmp_path / "mine.txt").write_text("чужое", encoding="utf-8")
    update.check(m.STAGE, make_release("v99.0.0"))
    m.apply_update()
    assert "99.0.0" in (tmp_path / "downdraft/__init__.py").read_text()
    assert (m.STAGE / "trial").exists() and (tmp_path / "mine.txt").exists()
    assert m.restore()                      # новая версия не запустилась
    assert (tmp_path / "downdraft/__init__.py").read_text() == "old"
    assert (tmp_path / "Downdraft.pyw").read_text() == "old"
    assert not (m.STAGE / "trial").exists()
    m.apply_update()                        # второй раз сломанное не ставится
    # by lozanovvv_
    assert (tmp_path / "Downdraft.pyw").read_text() == "old"


def browser_hands(monkeypatch, titles):
    """Руки с поддельным браузером: список открытых вкладок, последняя активна."""
    from downdraft import hands
    tabs = list(titles)
    game = types.SimpleNamespace(hwnd=1, title="Игра", pid=1)

    def front():
        # by lozanovvv_
        return types.SimpleNamespace(hwnd=2, title=tabs[-1], pid=2) if state["browser"] else game

    def press(keys):
        state["pressed"].append(keys)
        if keys == "ctrl+w":
            tabs.pop()
    state = {"browser": False, "pressed": [], "focused": []}
    monkeypatch.setattr(fake, "foreground", front, raising=False)
    monkeypatch.setattr(fake, "press", press)
    monkeypatch.setattr(fake, "app_windows", lambda: [front()], raising=False)
    # by lozanovvv_
    monkeypatch.setattr(fake, "exe_name", lambda pid: "opera.exe", raising=False)
    monkeypatch.setattr(fake, "focus", lambda h: state["focused"].append(h) or True, raising=False)
    monkeypatch.setattr("time.sleep", lambda s: None)
    h = hands.Hands({"pace": "fast"}, lambda q: True)
    h.batch_start = 0.0

    def go(url, title, **extra):
        monkeypatch.setattr(h, "_opened", lambda *a: (state.update(browser=True),
                                                      tabs.append(title), front())[2])
        h._do({"do": "open", "name": url, **extra})
        # by lozanovvv_
        h._note_page()
    return h, tabs, state, go


def test_page_opened_for_an_answer_is_closed(monkeypatch):
    h, tabs, state, go = browser_hands(monkeypatch, ["Почта"])
    go("https://a.b/1", "Погода", lookup=True)
    go("https://a.b/2", "Погода завтра", lookup=True)
    assert h.tidy() == 2 and tabs == ["Почта"]
    assert state["focused"][-1] == 1            # человек вернулся туда, где был
    # by lozanovvv_
    go("https://youtube.com", "Видео")          # страницу просили открыть: она остаётся
    assert not h.pages and h.tidy() == 0 and tabs == ["Почта", "Видео"]


def test_page_of_the_user_is_never_closed(monkeypatch):
    import time
    h, tabs, state, go = browser_hands(monkeypatch, ["Почта"])
    go("https://a.b", "Погода", lookup=True)
    tabs.append("Чужая вкладка")                # активна уже другая вкладка
    assert h.tidy() == 0
    # by lozanovvv_
    go("https://a.b", "Курс", lookup=True)
    h.last_touch = time.monotonic() + 1         # человек щёлкнул по странице
    assert h.tidy() == 0
    h.last_touch = 0.0
    go("https://a.b", "Новости", lookup=True)
    h._do({"do": "key", "keys": "ctrl+tab"})    # агент сам сменил вкладку
    assert h.tidy() == 0
    go("https://a.b", "Цена", lookup=True)
    state["browser"] = False                    # впереди уже игра
    assert h.tidy() == 0 and "ctrl+w" not in state["pressed"]
# by lozanovvv_


def test_new_providers_pick_models_that_see():
    from downdraft import brain, config, ui
    from downdraft.api_engine import SITES, choose, thinking

    def m(*names):
        return [{"id": n} for n in names]
    assert choose("deepseek", m("deepseek-v4-pro"), "smart") == "deepseek-flash"
    k = m("kimi-k3.2-flash", "kimi-k3.1-pro", "kimi-k2.7-code", "kimi-k2.6")
    # by lozanovvv_
    assert choose("kimi", k, "fast") == "kimi-k3.2-flash"
    assert choose("kimi", k, "smart") == "kimi-k3.1-pro"
    g = m("glm-5.4", "glm-5.3", "glm-5.3-flash", "glm-5.3-flashx-legal", "glm-4.6v")
    assert choose("glm", g, "normal") == "glm-5.3-flash" and choose("glm", g, "smart") == "glm-5.4"
    assert choose("grok", m("grok-4.7", "grok-4.20", "grok-imagine-image-2.0"), "normal") \
        == "grok-4.7"
    assert choose("qwen", m("qwen3.8-flash", "qwen4-max", "qwen3.8-omni-flash"), "smart") \
        == "qwen4-max"
    assert choose("mistral", m("mistral-large-latest"), "fast") == "mistral-large-latest"
    assert thinking("deepseek", "auto", "normal") == {"thinking": {"type": "disabled"}}
    # by lozanovvv_
    assert thinking("qwen", "deep", "normal") == {"enable_thinking": True}
    assert set(config.ENGINES) == set(brain.TITLES) == {k for k, _ in ui.BRAINS}
    assert set(SITES) == set(config.ENGINES) - {"claude", "codex"} | {"anthropic", "openai"}
    assert all(("платно" in t) == bool(SITES.get(k, {}).get("paid")) for k, t in ui.BRAINS)
    assert brain.is_limit("http 402 Insufficient Balance")


def test_model_without_eyes_works_by_the_list(monkeypatch):
    import asyncio
    import base64
    # by lozanovvv_
    import io
    import json

    import httpx
    from PIL import Image

    from downdraft import api_engine
    pic = io.BytesIO()
    Image.new("RGB", (8, 8)).save(pic, "WEBP")
    raw, seen = base64.b64encode(pic.getvalue()).decode(), []
    # by lozanovvv_

    def serve(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": []})
        body = json.loads(request.content)
        seen.append(body)
        if "image_url" in json.dumps(body):
            return httpx.Response(400, text="this model does not support image input")
        return httpx.Response(200, json={"choices": [{"message": {
            "role": "assistant", "content": "Вижу кнопку."}}]})
    # by lozanovvv_
    client = httpx.AsyncClient
    monkeypatch.setattr(api_engine.keys, "get", lambda n: "k")
    monkeypatch.setattr(api_engine.httpx, "AsyncClient",
                        lambda **k: client(transport=httpx.MockTransport(serve), **k))
    b = types.SimpleNamespace(cfg={"mode": "normal", "think": "auto"}, feeds=[], finished="",
                              generation=0, turn=None, on_models=lambda n: None)

    async def go():
        e = api_engine.ApiEngine(b, "deepseek")
        await e.connect()
        # by lozanovvv_
        return await e.exchange([{"type": "image", "source": {"data": raw}},
                                 {"type": "text", "text": "1 Button"}], 0, 0.0)
    assert asyncio.run(go()) == ("Вижу кнопку.", None)
    assert len(seen) == 2 and seen[1]["thinking"] == {"type": "disabled"}


def test_big_three_first_and_the_rest_behind_others(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    # by lozanovvv_
    from downdraft import config, ui
    qt = QApplication.instance() or QApplication([])
    cfg = dict(config.DEFAULTS)
    p = ui.Panel()
    p.settings(cfg, [])
    p.changed.connect(lambda k, v: cfg.update({k: [*cfg[k], v] if k == "backup" else v}))
    titles = lambda: [r.title for r in p.rows]
    press = lambda name: next(r for r in p.rows if r.title.startswith(name)).click()
    p.b_close.click()
    assert titles().count("Подключение") == 1
    # by lozanovvv_
    press("Мозг")
    assert titles() == ["Claude", "Codex (ChatGPT)", "Gemini", "Другие"]
    press("Другие")
    assert "DeepSeek, платно" in titles() and "Claude" not in titles() and len(titles()) == 8
    p.b_close.click()
    assert p.sheet == "engine"
    press("Другие")
    press("DeepSeek")
    assert cfg["engine"] == "deepseek" and p.sheet == "main" and "Подключение" not in titles()
    press("Запасные ИИ")
    # by lozanovvv_
    assert titles() == ["Claude", "Codex (ChatGPT)", "Gemini", "Другие"]
    press("Другие")
    assert not any(t.startswith("DeepSeek") for t in titles())      # он уже основной
    press("Grok")
    p.fill()
    assert "1. Grok, платно" in titles()
    qt.processEvents()


def test_whose_key_is_needed():
    # by lozanovvv_
    from downdraft.api_engine import key_site
    plan = {"claude_access": "plan", "codex_access": "plan"}
    api = {"claude_access": "api", "codex_access": "api"}
    assert key_site(plan, "claude") == "" and key_site(plan, "codex") == ""
    assert key_site(api, "claude") == "anthropic" and key_site(api, "codex") == "openai"
    assert key_site(plan, "deepseek") == "deepseek"


def test_openai_by_key_speaks_responses(monkeypatch):
    import asyncio
    # by lozanovvv_
    import base64
    import io
    import json

    import httpx
    from PIL import Image

    from downdraft import api_engine
    pic = io.BytesIO()
    Image.new("RGB", (8, 8)).save(pic, "WEBP")
    # by lozanovvv_
    raw, sent = base64.b64encode(pic.getvalue()).decode(), []
    answers = [[{"type": "reasoning", "id": "r1", "encrypted_content": "x"},
                {"type": "function_call", "call_id": "c1", "name": "look", "arguments": "{}"}],
               [{"type": "message", "content": [{"type": "output_text", "text": "Готово."}]}]]

    def serve(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [
                {"id": "gpt-6.1-terra"}, {"id": "gpt-5.6-terra"}, {"id": "gpt-6.1-terra-pro"}]})
        assert request.url.path == "/v1/responses"
        # by lozanovvv_
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"status": "completed", "output": answers[len(sent) - 1]})
    client = httpx.AsyncClient
    monkeypatch.setattr(api_engine.keys, "get", lambda n: "k" if n == "openai" else "")
    monkeypatch.setattr(api_engine.httpx, "AsyncClient",
                        lambda **k: client(transport=httpx.MockTransport(serve), **k))

    async def call(name, args):
        return {"content": [{"type": "image", "data": raw, "mimeType": "image/webp"},
                            {"type": "text", "text": "screen"}]}
    # by lozanovvv_
    b = types.SimpleNamespace(cfg={"mode": "normal", "think": "auto"}, feeds=[], finished="",
                              generation=0, turn=None, call=call, on_models=lambda n: None)

    async def go():
        e = api_engine.OpenAiEngine(b, "openai", "codex")
        await e.connect()
        return await e.exchange([{"type": "image", "source": {"data": raw}},
                                 {"type": "text", "text": "что на экране"}], 0, 0.0)
    assert asyncio.run(go()) == ("Готово.", None)
    assert sent[0]["model"] == "gpt-6.1-terra" and sent[0]["reasoning"] == {"effort": "none"}
    # by lozanovvv_
    kinds = [i.get("type") or i["role"] for i in sent[1]["input"]]
    assert kinds == ["user", "reasoning", "function_call", "function_call_output", "user"]
    assert sent[1]["input"][4]["content"][0]["type"] == "input_image"


def test_russian_reading():
    from downdraft.reading import number, russian, sentences
    assert russian("Сейчас 15:30, осталось 2 минуты и 1 сообщение") == \
        "Сейчас пятнадцать тридцать, осталось две минуты и одно сообщение"
    assert russian("26 декабря 2026 года, −5°C, 20%") == \
        "двадцать шестого декабря две тысячи двадцать шестого года, минус пять градусов, " \
        "двадцать процентов"
    # by lozanovvv_
    assert russian("Открыл Discord и YouTube Music") == "Открыл дискорд и ютуб мьюзик"
    assert number(1_002_041) == "один миллион две тысячи сорок один"
    assert not __import__("re").search("[A-Za-z0-9]", russian("RTX 5060, report_v2.docx, a1b2"))
    assert list(sentences("Готово. Письмо открыто! Читать?")) == \
        ["Готово.", "Письмо открыто!", "Читать?"]


def test_voice_process_answers_and_recovers(monkeypatch):
    import io
    import json
    # by lozanovvv_

    from downdraft import mouth
    started = []

    class Child:
        def __init__(self, *a, **k):
            started.append(self)
            sound = np.ones(4, "f4").tobytes()
            self.stdin = io.BytesIO()
            self.stdout = io.BytesIO(b'{"notice": "wait"}\n' + json.dumps(
                # by lozanovvv_
                {"rate": 48000, "size": len(sound)}).encode() + b"\n" + sound)

        def poll(self):
            return None

        def kill(self):
            pass

        def wait(self, t):
            pass
    # by lozanovvv_
    monkeypatch.setattr(mouth.subprocess, "Popen", Child)
    told = []
    s = mouth.Speaker(told.append)
    rate, sound = s.ask("eugene", False, "Готово.")
    assert rate == 48000 and len(sound) == 4 and told == ["wait"]
    with pytest.raises(RuntimeError):       # процесс голоса умер
        s.ask("eugene", False, "Ещё.")
    s.close()
    s.ask("eugene", False, "Снова.")
    assert len(started) == 2
# by lozanovvv_


def test_installer_pages_slide(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "installer"))
    from PySide6.QtWidgets import QApplication
    qt = QApplication.instance() or QApplication([])
    import installer
    w = installer.Window()
    # by lozanovvv_
    w.show()
    w._next()
    assert w.page == 1 and w.shots and all(p.isHidden() for p in w.parts)
    w._next()                               # нажали ещё раз, не дождавшись перехода
    for _ in range(40):
        w.last -= 0.05
        w._tick()
    assert w.page == 2 and not w.shots and all(p.isVisible() for p in w.parts)
    w._back()
    w._settle()
    # by lozanovvv_
    w._choose("engine", "gemini")
    assert [c.level.to for c in w.parts[:4]] == [0, 0, 1, 0]
    monkeypatch.setattr(installer, "moves", False)      # анимации выключены в системе
    w._next()
    assert w.page == 2 and not w.shots
    w.clock.stop()
    qt.processEvents()
