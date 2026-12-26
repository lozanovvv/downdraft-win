"""Готовит русский текст к чтению вслух: числа словами, латиница русскими буквами."""
import re

ONES = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать " \
    "тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
TENS = "_ _ двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
HUNDREDS = "_ сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split()
BIG = [("тысяча", "тысячи", "тысяч"), ("миллион", "миллиона", "миллионов"),
       ("миллиард", "миллиарда", "миллиардов")]
UNITS = {"%": ("процент", "процента", "процентов"), "°C": ("градус", "градуса", "градусов"),
         # by lozanovvv_
         "°": ("градус", "градуса", "градусов"), "₽": ("рубль", "рубля", "рублей"),
         "руб": ("рубль", "рубля", "рублей"), "$": ("доллар", "доллара", "долларов"),
         "€": ("евро",) * 3, "км/ч": ("километр в час", "километра в час", "километров в час"),
         "м/с": ("метр в секунду", "метра в секунду", "метров в секунду"),
         "км": ("километр", "километра", "километров"), "кг": ("килограмм", "килограмма", "килограммов"),
         "ГБ": ("гигабайт", "гигабайта", "гигабайт"), "МБ": ("мегабайт", "мегабайта", "мегабайт"),
         "мин": ("минута", "минуты", "минут"), "сек": ("секунда", "секунды", "секунд"),
         "GB": ("гигабайт", "гигабайта", "гигабайт"), "MB": ("мегабайт", "мегабайта", "мегабайт"),
         "FPS": ("кадр в секунду", "кадра в секунду", "кадров в секунду")}
SHE = r"(минут|секунд|вкладк|папк|страниц|песн|строк|кнопк|программ|ошибк|недел|картинк|заметк|" \
    r"задач|ссылк|стать|игр|модел|верси|фотографи|копи|запис|новост|встреч|серв?ерн)"
# by lozanovvv_
WORDS = {
    "youtube": "ютуб", "discord": "дискорд", "google": "гугл", "chrome": "хром", "opera": "опера",
    "gx": "джи икс", "windows": "виндоус", "telegram": "телеграм", "whatsapp": "вотсап",
    "steam": "стим", "spotify": "спотифай", "downdraft": "даундрафт", "claude": "клод",
    "chatgpt": "чат джипити", "gpt": "джипити", "codex": "кодекс", "openai": "оупен эй ай",
    "gemini": "джемини", "deepseek": "дипсик", "grok": "грок", "github": "гитхаб",
    "minecraft": "майнкрафт", "roblox": "роблокс", "rust": "раст", "excel": "эксель",
    "word": "ворд", "powerpoint": "пауэрпоинт", "photoshop": "фотошоп", "premiere": "премьер",
    "instagram": "инстаграм", "facebook": "фейсбук", "tiktok": "тикток", "twitch": "твич",
    "netflix": "нетфликс", "gmail": "джимейл", "firefox": "файрфокс", "edge": "эдж",
    # by lozanovvv_
    "microsoft": "майкрософт", "apple": "эпл", "mac": "мак", "macos": "макос", "iphone": "айфон",
    "android": "андроид", "wi-fi": "вайфай", "wifi": "вайфай", "bluetooth": "блютус",
    "python": "пайтон", "javascript": "джаваскрипт", "java": "джава", "studio": "студио",
    "code": "код", "visual": "вижуал", "notion": "ноушен", "zoom": "зум", "epic": "эпик",
    "games": "геймс", "game": "гейм", "launcher": "лаунчер", "music": "мьюзик", "store": "стор",
    "ok": "окей", "okay": "окей", "online": "онлайн", "offline": "офлайн", "wikipedia": "википедия",
    "reddit": "реддит", "amazon": "амазон", "drive": "драйв", "docs": "докс", "mail": "мейл",
    "enter": "энтер", "ctrl": "контрол", "shift": "шифт", "alt": "альт", "tab": "таб",
    "escape": "эскейп", "esc": "эскейп", "space": "пробел", "backspace": "бэкспейс",
    "delete": "делит", "the": "зэ", "live": "лайв", "file": "файл", "new": "нью", "home": "хоум"}
# by lozanovvv_
LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    "эй би си ди и эф джи эйч ай джей кей эл эм эн оу пи кью ар эс ти ю ви дабл-ю икс уай зет").split()))
SOUNDS = [("cx", "кс"), ("tion", "шен"), ("sch", "ш"), ("igh", "ай"), ("sh", "ш"), ("ch", "ч"), ("th", "т"),
          ("ph", "ф"), ("ck", "к"), ("oo", "у"), ("ee", "и"), ("ea", "и"), ("ou", "ау"),
          ("ai", "ей"), ("ay", "ей"), ("ey", "и"), ("ow", "оу"), ("qu", "кв"), ("wh", "в"),
          ("ge", "дж"), ("ce", "с"), ("ci", "си"), ("cy", "си")]
PLAIN = dict(zip("abcdefghijklmnopqrstuvwxyz",
                 "а б к д е ф г х и дж к л м н о п к р с т у в в кс и з".split()))


# by lozanovvv_
MONTHS = "январ|феврал|март|апрел|мая|июн|июл|август|сентябр|октябр|ноябр|декабр"


def plural(n, forms):
    n = abs(n) % 100
    return forms[2 if 10 < n < 20 or n % 10 in (0, 5, 6, 7, 8, 9) else 0 if n % 10 == 1 else 1]


def number(n, kind="he"):
    """Целое число словами. kind: he | she | it, для «один, одна, одно»."""
    # by lozanovvv_
    if n < 0:
        return "минус " + number(-n, kind)
    if n >= 10 ** 12:
        return " ".join(ONES[int(d)] for d in str(n))
    if n == 0:
        return ONES[0]
    out = []
    for power in (3, 2, 1, 0):
        part = n // 1000 ** power % 1000
        if not part:
            # by lozanovvv_
            continue
        sort = kind if not power else "she" if power == 1 else "he"
        if part >= 100:
            out.append(HUNDREDS[part // 100])
        rest = part % 100
        if rest >= 20:
            out.append(TENS[rest // 10])
            rest %= 10
        if rest:
            out.append({(1, "she"): "одна", (1, "it"): "одно", (2, "she"): "две"}.get(
                # by lozanovvv_
                (rest, sort), ONES[rest]))
        if power:
            out.append(plural(part, BIG[power - 1]))
    return " ".join(out)


def _which(n, end):
    """Порядковое от 1 до 99: end «ого» даёт «шестого», end «ое» даёт «шестое»."""
    if n >= 20 and n % 10:
        return TENS[n // 10] + " " + _which(n % 10, end)
    # by lozanovvv_
    root = {2: "втор", 3: "трет", 4: "четверт", 6: "шест", 7: "седьм", 8: "восьм",
            1: "перв", 40: "сороков"}.get(n) or \
        (TENS[n // 10] if n >= 20 else ONES[n]).rstrip("ь")
    root = {"пятьдесят": "пятидесят", "шестьдесят": "шестидесят", "семьдесят": "семидесят",
            "восемьдесят": "восьмидесят", "девяносто": "девяност"}.get(root, root)
    if n == 3:
        end = {"ого": "ьего", "ое": "ье", "ый": "ий", "ом": "ьем"}[end]
    if n in (2, 6, 7, 8, 40) and end == "ый":
        end = "ой"
    return root + end
# by lozanovvv_


def _year(n, after):
    end = "ого" if after.lstrip().startswith("года") else \
        "ом" if after.lstrip().startswith("году") else "ый"
    if not n % 100:
        return number(n)
    return (number(n - n % 100) + " " + _which(n % 100, end)).replace("одна тысяча", "тысяча")


# by lozanovvv_
def _day(m):
    today = re.match(r"(сегодня|завтра|вчера|это)\b", m[1] or "", re.I)
    return (m[1] or "") + _which(int(m[2]), "ое" if today else "ого") if int(m[2]) else m[0]


def _numbers(text):
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", text)       # 12 000 → 12000
    text = re.sub(r"([$€₽])\s?(\d+(?:[.,]\d+)?)", r"\2 \1", text)

    def clock(m):
        # by lozanovvv_
        h, mm = int(m[1]), int(m[2])
        return number(h) + (" ноль " + number(mm) if 0 < mm < 10 else
                            " ноль-ноль" if not mm else " " + number(mm))
    text = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)\b(?!:)", clock, text)
    text = re.sub(r"\b\d+(?:\.\d+){2,}\b",                                  # версия 2.2.1
                  lambda m: " ".join(number(int(x)) for x in m[0].split(".")), text)

    text = re.sub(r"\b(\d{4})(?=\s?(?:года|году|год|г\.))", lambda m: _year(int(m[1]), text[m.end():]),
                  text)
    text = re.sub(r"(\w+\s+)?\b([12]?\d|3[01])(?=\s(?:%s))" % MONTHS, _day, text)
    # by lozanovvv_
    names = "|".join(map(re.escape, sorted(UNITS, key=len, reverse=True)))

    def unit(m):
        forms, part = UNITS[m[4]], m[3]
        kind = "she" if forms[0].split()[0].endswith("а") and not part else "he"
        said = number(int(m[2]), kind) + (" и " + number(int(part)) if part else "")
        return f"{'минус ' if m[1] else ''}{said} " \
            f"{forms[1] if part else plural(int(m[2]), forms)}"
    text = re.sub(r"(?:(?<=\s)|^)?([-−](?<![\w]-))?(\d+)(?:[.,](\d{1,2}))?\s?(%s)(?![A-Za-zА-Яа-яё])"
                  % names, unit, text)
    # by lozanovvv_
    text = re.sub(r"(?<=\d)-(?:й|я|е|го|му|м|х)\b", "", text)
    text = re.sub(r"(?<=\d)\s?[-–:]\s?(?=\d)", " ", text)         # счёт 3-2, отрезок 5–10

    def one(m):
        whole, part = int(m[2]), m[3]
        word = re.match(r"\s*([а-яё]*)", m.string[m.end():], re.I)[1].lower()
        kind = "she" if re.match(SHE, word) else \
            "it" if word[-1:] in ("о", "е") and whole % 10 == 1 and whole % 100 != 11 else "he"
        said = number(whole, "he" if part else kind)
        return f" {'минус ' if m[1] else ''}{said}{' и ' + number(int(part)) if part else ''} "
    # by lozanovvv_
    return re.sub(r"(?:(?<=\s)([-−]))?(\d+)(?:[.,](\d+))?", one, text)


def _latin(m):
    word = m[0]
    low = word.lower()
    if low in WORDS:
        return WORDS[low]
    if word.isupper() and len(word) <= 5 or not re.search("[aeiouy]", low):
        return " ".join(LETTERS[c] for c in low if c in LETTERS)
    # by lozanovvv_
    low = re.sub(r"(?<=[^aeiou])e$", "", low) if len(low) > 3 else low
    low = re.sub(r"([a-z])\1", lambda d: d[0] if d[0] in ("oo", "ee") else d[1], low)
    out = ""
    while low:
        for a, b in SOUNDS:
            if low.startswith(a):
                out, low = out + b, low[len(a):]
                break
        else:
            out, low = out + ("й" if low[0] == "y" and out[-1:] in tuple("аеиоу")
                              # by lozanovvv_
                              else PLAIN.get(low[0], "")), low[1:]
    return out


def russian(text):
    text = re.sub(r"\bwi-?fi\b", "вайфай", text, flags=re.I)
    text = text.replace("№", " номер ").replace("&", " и ").replace("+", " плюс ")
    text = _numbers(text)
    text = re.sub(r"(?<=\w)\.(?=[A-Za-z]{2,5}\b)", " ", text)         # отчёт.docx
    text = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", text) if not re.search(
        # by lozanovvv_
        "|".join(WORDS), text, re.I) else text
    text = re.sub(r"[A-Za-z]+", _latin, text)
    text = " ".join(re.sub(r"[^а-яёА-ЯЁ.,!?:;…\-—– ]", " ", text).split())
    return re.sub(r"\s+([.,!?:;…])", r"\1", text)


def sentences(text, longest=220):
    """Фразы по одной: первая звучит, пока готовится следующая."""
    for part in re.split(r"(?<=[.!?…])\s+", text):
        while len(part) > longest:
            # by lozanovvv_
            cut = part.rfind(",", 0, longest)
            cut = cut + 1 if cut > 40 else (part.rfind(" ", 0, longest) or longest)
            yield part[:cut].strip()
            part = part[cut:].strip()
        if re.search(r"\w", part):
            yield part
