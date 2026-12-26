<p align="center"><b>English</b> · <a href="README.ru.md">Русский</a></p>

<p align="center"><img src="docs/banner.png" alt="Downdraft" width="100%"></p>

<p align="center">
<b>An agent that starts working while you are still speaking.</b><br>
It sees the screen, clicks, types, opens apps and answers aloud. Talk to it freely or hold <kbd>F8</kbd>.<br>
Written in Python from scratch. Interface and commands in English and Russian.
</p>

<table align="center">
<tr>
<td align="center" width="25%"><h3>2.8 s</h3>to open Notepad and type a greeting<br><sub>Claude, one spoken phrase</sub></td>
<td align="center" width="25%"><h3>32 ms</h3>from the key press to a live microphone<br><sub>closed again on release</sub></td>
<td align="center" width="25%"><h3>11</h3>AIs that take over from each other<br><sub>same task, same spot</sub></td>
<td align="center" width="25%"><h3>$0</h3>on top of what you already have<br><sub>with a subscription or a free tier</sub></td>
</tr>
</table>

<p align="center"><img alt="version 2.1.0" src="https://img.shields.io/badge/version-2.1.0-ff9f6b?style=flat-square"> <img alt="Windows 10 | 11 x64" src="https://img.shields.io/badge/Windows_10_%7C_11-x64-3f7391?style=flat-square"> <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3f7391?style=flat-square"> <img alt="license MIT" src="https://img.shields.io/badge/license-MIT-5b6b76?style=flat-square"> <a href="https://github.com/lozanovvv/downdraft-win/actions"><img alt="tests" src="https://github.com/lozanovvv/downdraft-win/actions/workflows/test.yml/badge.svg"></a></p>

<p align="center"><a href="https://github.com/lozanovvv/downdraft-win/releases/latest/download/Downdraft-Setup.exe"><img alt="DOWNLOAD FOR WINDOWS" src="https://img.shields.io/badge/DOWNLOAD_FOR_WINDOWS-ff8a4c?style=for-the-badge"></a> <a href="https://github.com/lozanovvv/downdraft-mac"><img alt="MAC VERSION" src="https://img.shields.io/badge/MAC_VERSION-17222b?style=for-the-badge&logo=apple&logoColor=white"></a></p>

<p align="center"><sub>Made by one person: lozanovvv_</sub></p>

> [!WARNING]
> **Do not run Downdraft next to games with anti-cheat.** It presses keys and moves the mouse by software, and an anti-cheat may treat that as cheating and ban the account. Quit it from the tray first.

> [!IMPORTANT]
> **Screenshots go to the AI that is working on your task.** Speech recognition and the voice stay on your computer. The free tier of Gemini uses what it receives to improve Google products. Close anything that must not be seen.

## What it does

| Say | It will |
|---|---|
| “Open Notepad and write a shopping list” | open the app while you are still talking, then type |
| “What is the weather in Dubai?” | look it up, answer aloud and close the page |
| “Tell me when the download is done” | watch that window, even when it is covered |
| “Show me where dark mode is” | circle the place instead of clicking |
| “Hold W for three seconds” | hold the key and let go on “stop” |
| “Reply to Ilya that I am late” | write it and ask before sending |

## Several AIs at once

Pick a main one and any number of spares. When a limit runs out, the next AI takes the same task from the same spot and is told what has already been done, so nothing is sent twice. Half an hour later the main one is tried again.

| AI | How it connects | Cost |
|---|---|---|
| **Claude** | your Claude subscription or an Anthropic API key | included in the subscription; the key is paid by use |
| **Codex** | your ChatGPT account or an OpenAI API key | included in the plan; the key is paid by use |
| **Gemini** | a key from Google AI Studio | free tier |
| **DeepSeek**, **Grok**, **Qwen**, **Kimi**, **GLM**, **Mistral** | your key from the service | paid from your balance there |
| **OpenRouter** | a key, free models only | free tier |
| **Ollama** | runs on your computer | free, no limits |

Keys are kept in the password store of the system, never in files.

Paid services charge you for every request, so set a spending limit in their account.

## Voices

Answers are spoken on your computer, in the language of the answer. Four voices, each with a Russian pair: John, Norman, Bryce and Kristin. Or pick the voice of the system, or switch it off.

## Install

<p align="center"><img src="docs/installer.png" alt="Installer" width="100%"></p>

1. [Download Downdraft-Setup.exe](https://github.com/lozanovvv/downdraft-win/releases/latest/download/Downdraft-Setup.exe) and run it.
2. Choose the language, the AI, the voice and the options. Python and everything else is installed for you, without administrator rights.
3. Press <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> and speak.

> [!NOTE]
> The file has no paid signature, so SmartScreen may warn: More info, Run anyway. The installer is built by [GitHub Actions](https://github.com/lozanovvv/downdraft-win/actions) from this code.

**Updates install themselves.** Downdraft looks at the releases of this repository, checks the SHA-256 sum, waits until you have not used it for ten minutes and restarts. If the new version does not start, the old one comes back. Switch it off in Settings, More.

## Controls

| | |
|---|---|
| <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> | show or hide |
| <kbd>F8</kbd> | talk while it is held, in “talk by button” mode |
| <kbd>Esc</kbd> <kbd>Esc</kbd> | stop at once |
| move the mouse | take over, the agent waits |
| arrow next to the circle | settings: AI, model, how long it thinks, voice, microphone |

## What it will not do

- Type passwords, card numbers or codes.
- Pay without asking, even with “allow everything” on.
- Send, delete, install or grant access without asking, unless you turned “allow everything” on.
- Press its own buttons.

## More

- [Full guide, in Russian](docs/GUIDE.ru.md)
- Code is under the MIT licence. The Piper voice engine is installed separately and is GPL-3.0. English voices are in the public domain. The Russian voice paired with Bryce is for non-commercial use only (CC BY-NC-SA 4.0).
- Not affiliated with any of the AI services named here.

<p align="right"><sub>by lozanovvv_</sub></p>
