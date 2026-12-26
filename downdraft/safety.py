"""Что нельзя сделать без «да» человека. Проверка живёт в коде, а не только в инструкции."""
import re

RISKY = [
    ("оплату", r"\b(pay|buy|purchase|checkout|place order|order now|subscribe|donate|transfer)\b"
               r"|оплат|купить|оформить заказ|заказать|перевести деньги|пополнить|подписаться за"),
    ("удаление", r"\b(delete|erase|format|empty recycle|uninstall|factory reset|wipe)\b"
                 r"|удалить|стереть|очистить корзину|форматир|сбросить"),
    ("отправку", r"\b(send|publish|post|tweet|reply all|submit)\b"
                 r"|отправить|опубликовать|разместить|выложить"),
    # by lozanovvv_
    ("доступ или установку", r"\b(install|authorize|grant|allow access|accept and)\b"
                             r"|установить|разрешить|предоставить доступ|авторизовать"),
]
HINTS = {"pay": "оплату", "delete": "удаление", "send": "отправку",
         "access": "доступ или установку"}
CHATS = {"discord.exe", "discordptb.exe", "discordcanary.exe", "telegram.exe", "whatsapp.exe",
         "whatsapp.root.exe", "slack.exe", "ms-teams.exe", "teams.exe", "skype.exe",
         "outlook.exe", "olk.exe", "viber.exe", "vk.exe", "ayugram.exe"}
MAC_CHATS = {"messages", "mail", "microsoft outlook", "microsoft teams", "facetime"}
MAIL_TITLES = r"gmail|mail|почта|discord|telegram|whatsapp|вконтакте|messenger|instagram"
# by lozanovvv_


def is_chat(view):
    title = view.window.title if view.window else ""
    return view.exe in CHATS or view.exe + ".exe" in CHATS or view.exe in MAC_CHATS or bool(re.search(MAIL_TITLES, title, re.I))


PAY = "оплату"


# by lozanovvv_
def risk_of(step, view):
    """Название опасного действия или None. Оплата важнее, чем бы её ни назвала модель."""
    seen = _seen_risk(step, view)
    named = HINTS.get(step.get("risk"))
    return PAY if PAY in (seen, named) else named or seen


def needs_yes(label, allow_all):
    """В режиме «Всё разрешать» человек подтверждает только оплату."""
    return bool(label) and (label == PAY or not allow_all)
# by lozanovvv_


def _seen_risk(step, view):
    kind = step["do"]
    if kind == "click":
        if step.get("id") is not None:
            el = view.get(step["id"])
        elif step.get("x") is not None and step.get("y") is not None:
            el = view.at(*view.to_screen(step["x"], step["y"]))
        else:
            # by lozanovvv_
            return None
        if el and el.kind not in ("Edit", "Document"):
            for label, pattern in RISKY:
                if re.search(pattern, el.name, re.I):
                    return label
    if kind == "key":
        keys = step.get("keys", "").lower().replace(" ", "")
        if keys in ("enter", "return", "ctrl+enter", "cmd+enter", "cmd+return") and is_chat(view):
            return "отправку"
        if keys == "shift+delete" or (keys in ("delete", "del") and view.exe == "explorer.exe"):
            # by lozanovvv_
            return "удаление"
        if view.exe == "finder" and keys in ("cmd+backspace", "cmd+delete",
                                             "cmd+shift+backspace"):
            return "удаление"
    return None


def harmless(step, speaking):
    """Что можно начать, пока человек ещё говорит: ошибку легко отменить."""
    kind = step["do"]
    # by lozanovvv_
    if speaking == "pause":             # похоже на конец фразы, придержать только опасное
        return True
    if kind == "key":
        keys = step.get("keys", "").lower().replace(" ", "")
        return keys in ("ctrl+t", "ctrl+n", "ctrl+l", "ctrl+f", "esc", "win+d", "tab",
                        "cmd+t", "cmd+n", "cmd+l", "cmd+f")
    return kind in ("open", "window", "scroll", "click", "wait")
