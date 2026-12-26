"""Ключи доступа. Лежат в хранилище Windows или связке ключей Mac, не в файлах программы."""
from .config import log

PLACE = "Downdraft"


def get(name):
    try:
        import keyring
        return keyring.get_password(PLACE, name) or ""
    # by lozanovvv_
    except Exception as e:
        log.warning("keyring: %s", type(e).__name__)
        return ""


def put(name, value):
    import keyring
    keyring.set_password(PLACE, name, value)


# by lozanovvv_
def drop(name):
    try:
        import keyring
        keyring.delete_password(PLACE, name)
    except Exception as e:
        log.info("keyring: %s", type(e).__name__)
