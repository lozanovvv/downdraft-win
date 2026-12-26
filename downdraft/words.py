"""Язык программы. Тексты в коде русские, английские берутся отсюда при показе."""
import re

now = "ru"

EN = {
    # настройки
    "Разговор": "Talking", "Слушать всегда": "Always listen",
    "Говорить по кнопке": "Talk by button", "Кнопка разговора": "Talk button",
    "Мышь, «назад»": "Mouse, back button", "Мышь, «вперёд»": "Mouse, forward button",
    # by lozanovvv_
    "Правый Option": "Right Option", "Мозг": "Main AI", "Запасные ИИ": "Spare AIs", "Нет": "None",
    "Ollama, на этом ПК": "Ollama, on this computer", "Модель": "Model", "Быстрая": "Fast",
    "Обычная": "Normal", "Самая умная": "Smartest", "Как думает": "Thinking",
    "Автоматически": "Automatic", "Отвечает сразу": "Answers at once",
    "Недолго думает": "Thinks a little", "Думает тщательно": "Thinks thoroughly",
    "Язык речи": "Speech language", "Русский и английский": "Russian and English",
    "Русский": "Russian", "Английский": "English", "Распознавание": "Speech recognition",
    "Быстрое": "Fast", "Точное": "Accurate", "Максимальное (3 ГБ)": "Best (3 GB)",
    "Голос ответа": "Voice", "Выключен": "Off", "Айдар": "Alex", "Евгений": "James",
    "Ксения": "Sarah", "Бая": "Olivia", "Голос Mac": "Mac voice",
    # by lozanovvv_
    "Голос Windows": "Windows voice", "Скорость курсора": "Cursor speed", "Медленно": "Slow",
    "Обычно": "Normal", "Мгновенно": "Instant", "Микрофон": "Microphone", "Системный": "System",
    "Язык программы": "Interface language", "Не найден": "Not found",
    "Всё разрешать": "Allow everything", "Запускать вместе с Windows": "Start with Windows",
    "Запускать вместе с Mac": "Start with the Mac",
    "Видно на демонстрации экрана": "Visible on screen share",
    "Обновлять автоматически": "Update automatically", "Ещё": "More",
    "Язык, микрофон, запуск": "Language, microphone, startup",
    "Downdraft обновлён до версии {}.": "Downdraft was updated to version {}.",
    "Настройки": "Settings",
    # by lozanovvv_
    "Назад": "Back", "Свернуть настройки": "Close settings", "Скрыть": "Hide", "Войти": "Sign in",
    "Остановить": "Stop", "Выключить микрофон": "Turn the microphone off",
    "Включить микрофон": "Turn the microphone on", "Да, выполнить": "Yes, do it",
    "включено": "on", "выключено": "off", "выбрано": "selected",
    # трей и окна
    "Показать": "Show", "Напечатать команду…": "Type a command…", "Войти в аккаунт": "Sign in",
    "Открыть журнал": "Open the log", "Выход": "Quit", "Что сделать?": "What should I do?",
    "Включить": "Turn on", "Отмена": "Cancel",
    "Агент перестанет спрашивать перед отправкой, удалением, установкой и выдачей доступа. "
    "Ошибка распознавания тоже будет выполнена сразу.\n\nОплату он по-прежнему подтверждает, "
    # by lozanovvv_
    "пароли не вводит.\n\nВключить «Всё разрешать»?":
        "The agent will stop asking before it sends, deletes, installs or grants access. "
        "A misheard command will also run at once.\n\nIt still asks before paying and never "
        "types passwords.\n\nTurn on “Allow everything”?",
    "платно": "paid", "Другие": "Others", "Другие ИИ": "Other AIs", "Подключение": "Connection",
    "подключение": "connection", "По подписке": "Subscription", "По API-ключу": "API key",
    "Ключ Claude сохранён.": "The Claude key is saved.",
    "OpenAI: нужен рабочий ключ. Стрелочка у кружка, «Войти».":
        "OpenAI needs a working key. Press the arrow next to the circle, then “Sign in”.",
    "Claude: нужен рабочий ключ. Стрелочка у кружка, «Войти».":
        # by lozanovvv_
        "Claude needs a working key. Press the arrow next to the circle, then “Sign in”.",
    "Ключ {}. Страница, где он создаётся, открыта в браузере.\n\nСнимки экрана будут уходить в "
    "этот сервис. Запросы оплачиваются\nс вашего баланса в нём, поставьте там лимит расходов.":
        "Key for {}. The page where you create it is open in the browser.\n\nScreenshots will go "
        "to this service. Requests are paid\nfrom your balance there, set a spending limit.",
    "Ключ {}. Страница, где он создаётся, открыта в браузере.\n\nСнимки экрана будут уходить в "
    "этот сервис. На бесплатных условиях он может\nиспользовать их для улучшения своих продуктов.":
        "Key for {}. The page where you create it is open in the browser.\n\nScreenshots will go "
        "to this service. On free terms it may\nuse them to improve its products.",
    "Downdraft уже запущен. Значок находится в трее.":
        # by lozanovvv_
        "Downdraft is already running. Its icon is in the tray.",
    "Downdraft уже запущен. Значок находится в строке меню.":
        "Downdraft is already running. Its icon is in the menu bar.",
    # сообщения
    "Говорить по кнопке: {} или кружок. Держите, пока говорите, или нажмите один раз на одну фразу.":
        "Talk by button: {} or the circle. Hold it while you speak, or tap it for one phrase.",
    "Готово.": "Done.", "Ошибка: {}": "Error: {}", "Не выполнено: {}": "Not done: {}",
    "{}. Продолжает {}.": "{}. {} takes over.",
    "Открываю вход в браузере. Подтвердите его под своим аккаунтом.":
        "Opening the sign-in page. Confirm it with your account.",
    # by lozanovvv_
    "Голос недоступен: {}. Команды можно печатать.":
        "Speech is unavailable: {}. You can type commands.",
    "Голос ещё загружается, подождите.": "Speech is still loading, please wait.",
    "Микрофон недоступен. Проверьте настройки системы, Privacy & Security, Microphone. "
    "Команды можно печатать.":
        "The microphone is unavailable. Check the system settings: Privacy & Security, "
        "Microphone. You can type commands.",
    "Скачиваю {}. Это займёт несколько минут.": "Downloading {}. This takes a few minutes.",
    "{} установлен. Для входа выберите его в строке «Мозг» и нажмите «Войти».":
        "{} is installed. To sign in, pick it as the main AI and press “Sign in”.",
    # by lozanovvv_
    "Не удалось установить {}: {}": "Could not install {}: {}",
    "Теперь думает {}.": "{} is thinking now.", "{} подключён.": "{} is connected.",
    "{}: нужен рабочий ключ. Настройки, «Запасные ИИ», {}.":
        "{} needs a working key. Settings, Spare AIs, {}.",
    "{}: закончился лимит или баланс": "{}: the limit or the balance has run out",
    "{}: закончился лимит или баланс.": "{}: the limit or the balance has run out.",
    "Бесплатный лимит {} исчерпан": "The free limit of {} has run out",
    "Бесплатный лимит {} исчерпан.": "The free limit of {} has run out.",
    "Задача слишком длинная. Разбейте её на части.": "The task is too long. Split it up.",
    "Задача слишком длинная. Скажите «продолжай» или разбейте её на части.":
        # by lozanovvv_
        "The task is too long. Say “continue” or split it up.",
    "В Ollama нет модели, которая видит картинки и умеет вызывать инструменты.":
        "Ollama has no model that sees pictures and can call tools.",
    "У {} сейчас нет подходящей модели.": "{} has no suitable model right now.",
    "Ollama не запущена": "Ollama is not running", "Ollama не запущена.": "Ollama is not running.",
    "Нет связи с {}. Проверьте интернет и VPN.":
        "No connection to {}. Check the internet and VPN.",
    "Нет связи с {}": "No connection to {}", "Нет связи с {}.": "No connection to {}.",
    "Нет входа в {}. Стрелочка у кружка, «Войти».":
        "Not signed in to {}. Press the arrow next to the circle, then “Sign in”.",
    # by lozanovvv_
    "Нет входа в {}": "Not signed in to {}",
    "Лимит подписки Claude исчерпан. Быстрые команды продолжают работать.":
        "The Claude limit has run out. Quick commands still work.",
    "Лимит подписки Claude исчерпан": "The Claude limit has run out",
    "Лимит Codex исчерпан. Быстрые команды продолжают работать.":
        "The Codex limit has run out. Quick commands still work.",
    "Лимит Codex исчерпан": "The Codex limit has run out",
    "Вход в Claude завершён.": "Signed in to Claude.",
    "Вход в ChatGPT выполнен. Codex готов.": "Signed in to ChatGPT. Codex is ready.",
    "Вход в ChatGPT не завершён. Повторите: стрелочка у кружка, «Войти».":
        # by lozanovvv_
        "The ChatGPT sign-in was not finished. Try again: the arrow next to the circle, "
        "then “Sign in”.",
    "Codex не установлен. Выберите его в настройках ещё раз, программа скачает его.":
        "Codex is not installed. Pick it in the settings again and it will be downloaded.",
    "Codex закрылся. Повторите команду, программа запустит его заново.":
        "Codex has closed. Repeat the command and it will start again.",
    "Codex закрылся": "Codex has closed",
    "Загружаю распознавание речи. Первый раз это займёт несколько минут.":
        "Loading speech recognition. The first time takes a few minutes.",
    "распознавание речи не запустилось: {}": "speech recognition did not start: {}",
    # by lozanovvv_
    "Новое распознавание работает.": "The new speech recognition is on.",
    "Максимальной модели не хватило видеопамяти, оставлена точная.":
        "Not enough video memory for the best model, the accurate one stays.",
    "Максимальному распознаванию нужна видеокарта NVIDIA или чип Apple.":
        "The best recognition needs an NVIDIA card or an Apple chip.",
    "Готовлю максимальное распознавание. Первый раз скачивается около 3 ГБ, до этого работает "
    "прежнее.":
        "Preparing the best recognition. The first time downloads about 3 GB, the current one "
        "works until then.",
    "Модель речи не скачалась: {}. Работает прежняя.":
        # by lozanovvv_
        "The speech model was not downloaded: {}. The current one still works.",
    "Ошибка распознавания: {}": "Speech recognition error: {}",
    "Скачиваю русский голос, около 270 МБ. Один раз.":
        "Downloading the Russian voice, about 270 MB. Only once.",
    "Скачиваю английский голос, около 400 МБ. Один раз.":
        "Downloading the English voice, about 400 MB. Only once.",
    "Голос не сработал: {}. Ответы видны на экране.":
        "The voice failed: {}. Answers are shown on the screen.",
    "Горячая клавиша {} не работает: {}.": "The hotkey {} does not work: {}.",
    "сочетание занято другой программой": "another program uses it",
    # by lozanovvv_
    "нужны модификатор и одна клавиша": "it needs a modifier and one key",
    "Нужны разрешения: System Settings, Privacy & Security, Accessibility и Screen Recording. "
    "Затем перезапустите Downdraft.":
        "Permissions needed: System Settings, Privacy & Security, Accessibility and Screen "
        "Recording. Then restart Downdraft.",
    # подтверждения и отказы
    "Подтвердите {}: {}": "Confirm {}: {}", "оплату": "the payment", "удаление": "deleting",
    "отправку": "sending", "доступ или установку": "access or installation",
    "окно, вероятно, запущено от администратора, и Windows не пропускает туда нажатия":
        "the window probably runs as administrator and Windows blocks key presses there",
    # by lozanovvv_
    "macOS не пропускает нажатия. Дайте Downdraft доступ: System Settings, Privacy & Security, "
    "Accessibility":
        "macOS blocks key presses. Allow Downdraft in System Settings, Privacy & Security, "
        "Accessibility",
    "программа «{}» не найдена в меню «Пуск»": "“{}” was not found in the Start menu",
    "программа «{}» не найдена": "“{}” was not found",
    "На связи {}. Жду команду.": "{} here. Ready for a command.",
    "На связи голос windows.": "Windows voice here. Ready for a command.",
    "На связи голос mac.": "Mac voice here. Ready for a command.",
}
# by lozanovvv_
_forms = [(re.compile(re.escape(k).replace(r"\{\}", "(.+?)") + r"\Z", re.S), v)
          for k, v in sorted(EN.items(), key=lambda kv: -len(kv[0])) if "{}" in k]


def tr(text):
    """Перевод на язык программы. Незнакомый текст, например ответ ИИ, не меняется."""
    if now == "ru" or not text or not re.search("[а-яё]", text, re.I):
        return text
    if text in EN:
        return EN[text]
    # by lozanovvv_
    for form, out in _forms:
        m = form.match(text)
        if m:
            return out.format(*(tr(g) for g in m.groups()))
    if ", " in text and len(text) < 60:         # «Обычная, Sonnet»
        parts = [tr(p) for p in text.split(", ")]
        return ", ".join(parts)
    return text
