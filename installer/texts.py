"""Тексты установщика на двух языках."""
import sys

PC = "Mac" if sys.platform == "darwin" else "Windows"
MAC = sys.platform == "darwin"
T = {
    "ru": {
        "steps": ["Язык", "ИИ", "Настройка", "Установка"],
        "next": "Далее", "back": "Назад", "install": "Установить", "cancel": "Отменить",
        "close": "Закрыть", "open": "Запустить Downdraft", "again": "Повторить",
        # by lozanovvv_
        "lang_t": "Язык программы", "lang_s": "Его можно сменить потом в настройках.",
        "lang_ru": "Команды на русском и английском", "lang_en": "Menus and messages in English",
        "ai_t": "Кто будет думать", "ai_s": "Запасные ИИ добавите потом в настройках.",
        "claude": "Подписка Claude или API-ключ", "codex": "Аккаунт ChatGPT или API-ключ",
        "other": "Другой", "other_c": "DeepSeek, Grok, Qwen, GLM и ещё четыре",
        "other_s": "DeepSeek, Grok, Qwen, Kimi, GLM, Mistral, OpenRouter, Ollama",
        "paid": "Свой ключ, платно", "openrouter": "Свой ключ, бесплатные модели",
        "access": "Подключение", "access_o": ["По подписке", "По API-ключу, платно"],
        "gemini": "Бесплатный ключ, Google использует снимки экрана",
        "ollama": "На этом компьютере, бесплатно",
        # by lozanovvv_
        "opt_t": "Настройка", "opt_s": "Всё это меняется и после установки.",
        "talk": "Разговор", "talk_o": ["Слушать всегда", "По кнопке"],
        "voice": "Голос ответа", "voice_o": ["Дмитрий", "Денис", "Ирина", "Без голоса"],
        "hear": "Распознавание речи", "hear_o": ["Быстрое", "Точное"],
        "auto": f"Запускать вместе с {PC}", "desk": "Значок на рабочем столе",
        "models": "Скачать модели сразу, около 1,7 ГБ", "folder": "Папка", "change": "Изменить",
        "run_t": "Устанавливаю", "run_s": "Это займёт несколько минут.",
        "stages": ["Копирую файлы", "Ставлю Python", "Скачиваю компоненты",
                   "Подключаю видеокарту NVIDIA", "Подключаю ИИ", "Сохраняю настройки",
                   "Скачиваю модели речи и голоса", "Создаю значки"],
        # by lozanovvv_
        "done_t": "Готово",
        "done_s": "Вызов: Ctrl+Shift+Пробел.\nОстановить: двойной Esc.\nНастройки: стрелочка у кружка вверху экрана.",
        "done_login": "Вход в аккаунт откроется в браузере.",
        "done_key": "После запуска нажмите стрелочку у кружка, затем «Войти». Ключ API программа спросит там же.",
        "done_mac": "Mac спросит разрешения Accessibility, Screen Recording и Microphone. Включите их и запустите программу ещё раз.",
        "fail_t": "Не получилось", "fail_s": "Настройки сохранены. Журнал:\n",
        "stopped": "Установка отменена.",
        "space": "На диске мало места: нужно около {} ГБ, свободно {}.",
    },
    "en": {
        # by lozanovvv_
        "steps": ["Language", "AI", "Options", "Install"],
        "next": "Next", "back": "Back", "install": "Install", "cancel": "Cancel",
        "close": "Close", "open": "Start Downdraft", "again": "Try again",
        "lang_t": "Language", "lang_s": "You can change it later in the settings.",
        "lang_ru": "Команды на русском и английском", "lang_en": "Menus and messages in English",
        "ai_t": "Who will think", "ai_s": "Spare AIs can be added later in the settings.",
        "claude": "Claude subscription or API key", "codex": "ChatGPT account or API key",
        "other": "Other", "other_c": "DeepSeek, Grok, Qwen, GLM and four more",
        "other_s": "DeepSeek, Grok, Qwen, Kimi, GLM, Mistral, OpenRouter, Ollama",
        "paid": "Your key, paid", "openrouter": "Your key, free models",
        # by lozanovvv_
        "access": "Connection", "access_o": ["Subscription", "API key, paid"],
        "gemini": "A free key, Google may use the screenshots",
        "ollama": "On this computer, free",
        "opt_t": "Options", "opt_s": "All of this can be changed later.",
        "talk": "Talking", "talk_o": ["Always listen", "By button"],
        "voice": "Voice", "voice_o": ["John", "Norman", "Kristin", "No voice"],
        "hear": "Speech recognition", "hear_o": ["Fast", "Accurate"],
        "auto": f"Start with {PC}", "desk": "Desktop icon",
        "models": "Download the models now, about 1.7 GB", "folder": "Folder",
        "change": "Change",
        # by lozanovvv_
        "run_t": "Installing", "run_s": "This takes a few minutes.",
        "stages": ["Copying files", "Installing Python", "Downloading components",
                   "Setting up the NVIDIA card", "Connecting the AI", "Saving the options",
                   "Downloading speech and voice models", "Creating icons"],
        "done_t": "Ready",
        "done_s": "Call it: Ctrl+Shift+Space.\nStop it: Esc twice.\nSettings: the arrow next to the circle at the top of the screen.",
        "done_login": "The sign-in page will open in the browser.",
        "done_key": "After it starts, press the arrow next to the circle, then “Sign in”. It asks for an API key there too.",
        "done_mac": "The Mac will ask for Accessibility, Screen Recording and Microphone. Allow them and start the app again.",
        "fail_t": "It did not work", "fail_s": "Your settings are safe. Log:\n",
        # by lozanovvv_
        "stopped": "Installation cancelled.",
        "space": "Not enough disk space: about {} GB needed, {} free.",
    },
}
