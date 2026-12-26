<p align="center"><a href="README.md">English</a> · <b>Русский</b></p>

<p align="center"><img src="docs/banner.ru.png" alt="Downdraft" width="100%"></p>

<p align="center">
<b>Агент, который начинает работать, пока вы ещё говорите.</b><br>
Видит экран, щёлкает, печатает, открывает программы и отвечает голосом. Говорите свободно или держите <kbd>F8</kbd>.<br>
Написан на Python с нуля. Интерфейс и команды на русском и английском.
</p>

<table align="center">
<tr>
<td align="center" width="25%"><h3>2.8 s</h3>чтобы открыть Блокнот и написать «привет»<br><sub>Claude, одна фраза</sub></td>
<td align="center" width="25%"><h3>32 ms</h3>от нажатия кнопки до включённого микрофона<br><sub>отпустили, и он выключен</sub></td>
<td align="center" width="25%"><h3>5</h3>ИИ, которые подменяют друг друга<br><sub>та же задача, с того же места</sub></td>
<td align="center" width="25%"><h3>0 ₽</h3>сверх того, что у вас уже есть<br><sub>ваша подписка или бесплатный лимит</sub></td>
</tr>
</table>

<p align="center"><img alt="version 2.0.0" src="https://img.shields.io/badge/version-2.0.0-ff9f6b?style=flat-square"> <img alt="Windows 10 | 11 x64" src="https://img.shields.io/badge/Windows_10_%7C_11-x64-3f7391?style=flat-square"> <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3f7391?style=flat-square"> <img alt="license MIT" src="https://img.shields.io/badge/license-MIT-5b6b76?style=flat-square"> <a href="https://github.com/lozanovvv/downdraft-win/actions"><img alt="tests" src="https://github.com/lozanovvv/downdraft-win/actions/workflows/test.yml/badge.svg"></a></p>

<p align="center"><a href="https://github.com/lozanovvv/downdraft-win/releases/latest/download/Downdraft-Setup.exe"><img alt="DOWNLOAD FOR WINDOWS" src="https://img.shields.io/badge/DOWNLOAD_FOR_WINDOWS-ff8a4c?style=for-the-badge"></a> <a href="https://github.com/lozanovvv/downdraft-mac"><img alt="MAC VERSION" src="https://img.shields.io/badge/MAC_VERSION-17222b?style=for-the-badge&logo=apple&logoColor=white"></a></p>

<p align="center"><sub>Сделал один человек: lozanovvv_</sub></p>

> [!WARNING]
> **Не запускайте Downdraft рядом с играми с античитом.** Он программно нажимает клавиши и двигает мышь, а античит может счесть это читом и забанить аккаунт. Сначала закройте программу через значок.

> [!IMPORTANT]
> **Снимки экрана уходят тому ИИ, который выполняет задачу.** Распознавание речи и голос остаются на вашем компьютере. Бесплатный Gemini использует полученное для улучшения продуктов Google. Закройте то, что показывать нельзя.

## Что умеет

| Скажите | Он сделает |
|---|---|
| «Открой Блокнот и напиши список покупок» | откроет программу ещё до конца фразы, затем напечатает |
| «Скажи, когда закончится загрузка» | будет следить за окном, даже если его закрыли |
| «Покажи, где включить тёмную тему» | обведёт место на экране, но нажимать не станет |
| «Зажми W на три секунды» | удержит клавишу и отпустит по слову «стоп» |
| «Ответь Илье, что я опоздаю» | напишет и спросит перед отправкой |

## Несколько ИИ сразу

Выберите основной и любое число запасных. Когда лимит кончается, следующий ИИ берёт ту же задачу с того же места и знает, что уже сделано, поэтому второго письма не будет. Через полчаса снова пробуется основной.

| ИИ | Как подключается | Цена |
|---|---|---|
| **Claude** | ваша подписка Claude | входит в подписку |
| **Codex** | ваш аккаунт ChatGPT | входит в тариф |
| **Gemini** | ключ из Google AI Studio | бесплатный лимит |
| **OpenRouter** | ключ, только бесплатные модели | бесплатный лимит |
| **Ollama** | работает на вашем компьютере | бесплатно, без лимитов |

Ключи лежат в хранилище паролей системы, а не в файлах.

## Голоса

Ответы звучат прямо на вашем компьютере, на языке ответа. Четыре голоса, у каждого есть английская пара: Дмитрий и John, Денис и Norman, Руслан и Bryce, Ирина и Kristin. Можно выбрать голос системы или выключить.

## Установка

<p align="center"><img src="docs/installer.ru.png" alt="Установщик" width="100%"></p>

1. [Скачайте Downdraft-Setup.exe](https://github.com/lozanovvv/downdraft-win/releases/latest/download/Downdraft-Setup.exe) и запустите.
2. Выберите язык, ИИ, голос и настройки. Python и всё остальное поставится само, права администратора не нужны.
3. Нажмите <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> и говорите.

> [!NOTE]
> У файла нет платной подписи, поэтому SmartScreen может предупредить: «Подробнее», «Выполнить в любом случае». Установщик собирает [GitHub Actions](https://github.com/lozanovvv/downdraft-win/actions) из этого кода.

**Обновления ставятся сами.** Downdraft смотрит релизы этого репозитория, сверяет сумму SHA-256, ждёт, пока вы десять минут им не пользуетесь, и перезапускается. Если новая версия не запустилась, вернётся прежняя. Выключается в настройках, «Ещё».

## Управление

| | |
|---|---|
| <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> | показать или скрыть |
| <kbd>F8</kbd> | говорить, пока держите, в режиме «Говорить по кнопке» |
| <kbd>Esc</kbd> <kbd>Esc</kbd> | остановить сразу |
| подвигать мышь | перехватить управление, агент подождёт |
| стрелочка у кружка | настройки: ИИ, модель, как долго думает, голос, микрофон |

## Чего он не сделает

- Не введёт пароли, номера карт и коды.
- Не оплатит без вопроса, даже когда включено «Всё разрешать».
- Не отправит, не удалит, не установит и не выдаст доступ без вопроса, если вы сами не включили «Всё разрешать».
- Не нажмёт собственные кнопки.

## Подробнее

- [Полное руководство](docs/GUIDE.ru.md)
- Код под лицензией MIT. Движок голоса Piper ставится отдельно, под GPL-3.0. Английские голоса в общественном достоянии. Русский голос Руслан только для некоммерческого использования (CC BY-NC-SA 4.0).
- Проект не связан с Anthropic, OpenAI, Google, OpenRouter и Ollama.

<p align="right"><sub>by lozanovvv_</sub></p>
