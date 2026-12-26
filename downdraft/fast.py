"""Мгновенные команды: выполняются без обращения к Клоду."""
import re
import sys
import time

from . import win

STOP = re.compile(r"^(стоп|стой|хватит|отмена|отмени|остановись|прекрати|"
                  r"stop|cancel|abort)( (стоп|stop|пожалуйста|please))*$")
YES = re.compile(r"^(да|ага|давай|подтверждаю|разрешаю|конечно|yes|yeah|yep|confirm|"
                 # by lozanovvv_
                 r"go ahead)( (да|давай|подтверждаю|yes))*$")
NO = re.compile(r"^(нет|не надо|не нужно|отмена|запрещаю|отказано|no|nope|don'?t|cancel)"
                r"( (нет|не надо|no))*$")
KEYS = [
    (r"(сделай )?(по)?громче|прибавь (звук|громкость)|volume up|louder", "volumeup", 5),
    (r"(сделай )?(по)?тише|убавь (звук|громкость)|volume down|quieter", "volumedown", 5),
    (r"(выключи|включи) звук|без звука|mute|unmute", "volumemute", 1),
    (r"(поставь на )?паузу?|продолжи музыку|включи музыку|play|pause", "mediaplay", 1),
    (r"следующ(ий|ая) (трек|песня)|следующую песню|next (track|song)", "medianext", 1),
    (r"предыдущ(ий|ая) (трек|песня)|предыдущую песню|previous (track|song)", "mediaprev", 1),
    # by lozanovvv_
    (r"сверни вс[её]( окна)?|покажи рабочий стол|show desktop", "win+d", 1),
    (r"сверни окно|minimi[sz]e( window)?", "win+down", 1),
    (r"разверни окно|на весь экран|maximi[sz]e( window)?", "win+up", 1),
    (r"сделай скриншот|скриншот|take a screenshot|screenshot", "win+printscreen", 1),
    (r"новая вкладка|открой новую вкладку|new tab", "ctrl+t", 1),
]
if sys.platform == "darwin":
    SAME = {"win+d": "f11", "win+down": "cmd+m", "win+up": "ctrl+cmd+f",
            "win+printscreen": "cmd+shift+3", "ctrl+t": "cmd+t"}
    KEYS = [(pattern, SAME.get(keys, keys), n) for pattern, keys, n in KEYS]
# by lozanovvv_
SITES = {"ютуб": "https://www.youtube.com", "youtube": "https://www.youtube.com",
         "гитхаб": "https://github.com", "github": "https://github.com",
         "твич": "https://www.twitch.tv", "twitch": "https://www.twitch.tv",
         "гугл": "https://www.google.com", "google": "https://www.google.com",
         "почту": "https://mail.google.com", "gmail": "https://mail.google.com"}
OPEN = re.compile(r"^(?:открой|запусти|включи|open|launch|start)\s+(?:мне\s+|the\s+)?(.{2,40})$")


# «нажми Т», «нажми пробел два раза». Enter и Delete сюда не входят: их проверяет safety.
NAMES = {
    # by lozanovvv_
    "пробел": "space", "space": "space", "таб": "tab", "tab": "tab", "эскейп": "esc",
    "эск": "esc", "escape": "esc", "esc": "esc", "стрелку вверх": "up", "стрелку вниз": "down",
    "стрелку влево": "left", "стрелку вправо": "right", "тильду": "`", "слеш": "/", "слэш": "/",
    "а": "a", "эй": "a", "б": "b", "би": "b", "си": "c", "д": "d", "ди": "d", "е": "e",
    "ф": "f", "эф": "f", "джи": "g", "эйч": "h", "ай": "i", "джей": "j", "к": "k", "кей": "k",
    "эл": "l", "м": "m", "эм": "m", "эн": "n", "о": "o", "оу": "o", "пи": "p", "кью": "q",
    "ар": "r", "эс": "s", "т": "t", "тэ": "t", "ти": "t", "ви": "v", "дабл ю": "w", "икс": "x",
    "игрек": "y", "уай": "y", "зет": "z", "зэт": "z", "зед": "z",
}
TIMES = {"дважды": 2, "twice": 2, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5,
         # by lozanovvv_
         "two": 2, "three": 3, "four": 4, "five": 5}
TAP = re.compile(r"^(?:нажми|нажать|жми|press|hit)(?: на)?(?: the)?"
                 r"(?: клавишу| кнопку| букву| key| button| letter)? (.+?)"
                 r"(?: (?:(дважды|twice)|(\d{1,2}|два|две|три|четыре|пять|two|three|four|five)"
                 r" (?:раза?|times)))?$")



def tap(text):
    """(клавиша, сколько раз) для просьбы нажать одну безобидную клавишу или None."""
    # by lozanovvv_
    m = TAP.match(normal(text))
    if not m:
        return None
    name, times = m[1], m[2] or m[3]
    fn = re.fullmatch(r"(?:f|ф|эф) ?(\d{1,2})", name)
    if fn and 1 <= int(fn.group(1)) <= 12:
        key = f"f{int(fn.group(1))}"
    elif re.fullmatch(r"[a-z0-9]", name):
        key = name
    else:
        # by lozanovvv_
        key = NAMES.get(name)
    if not key:
        return None
    n = TIMES.get(times) or int(times or 1)
    return (key, n) if 1 <= n <= 20 else None


def normal(text):
    text = re.sub(r"[.,!?…«»\"]", " ", text.lower())
    text = re.sub(r"^\s*(саныч|клод|claude|downdraft|эй|пожалуйста|please)\s+", "", text)
    # by lozanovvv_
    return " ".join(text.split())


def plan(text):
    """Готовое действие для простой команды или None. Само ничего не выполняет."""
    t = normal(text)
    for pattern, keys, times in KEYS:
        if re.fullmatch(pattern, t):
            def press(keys=keys, times=times):
                win.yield_focus()
                # by lozanovvv_
                for _ in range(times):
                    win.press(keys)
            return press
    one = tap(text)
    if one:
        def strike(key=one[0], times=one[1]):
            win.yield_focus()
            for _ in range(times):
                win.press(key)
                time.sleep(0.03)
            # by lozanovvv_
            if win.guarded():
                raise RuntimeError(win.DEAF)
        return strike
    m = OPEN.match(t)
    # «открой Discord и напиши…» уже сложная задача, её ведёт Клод
    if m and not re.search(r"\b(и|а|затем|потом|там|где|and|then|in|на|в|с)\b", m.group(1)):
        name = m.group(1)
        if name in SITES:
            return lambda: win.open_target(SITES[name])
        if win.find_app(name):
            # by lozanovvv_
            return lambda: win.open_target(name)
    return None


def run(text):
    action = plan(text)
    if action:
        action()
    return bool(action)
