"""Запасные ИИ с общим протоколом: Gemini, бесплатные модели OpenRouter, локальная Ollama."""
import asyncio
import base64
import io
import json
import re
import time

import httpx
from PIL import Image
# by lozanovvv_

from . import keys
from .brain import PROMPT, SPECS
from .config import log

SITES = {
    "gemini": {"title": "Gemini", "url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "page": "https://aistudio.google.com/apikey"},
    "openrouter": {"title": "OpenRouter", "url": "https://openrouter.ai/api/v1",
                   "page": "https://openrouter.ai/settings/keys"},
    # by lozanovvv_
    "ollama": {"title": "Ollama", "url": "http://127.0.0.1:11434/v1", "page": ""},
}
EFFORT = {"off": "minimal", "some": "medium", "deep": "high"}
ROUNDS = 80                 # предел обращений на одну просьбу


def _version(name):
    m = re.search(r"(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0

# by lozanovvv_

def choose(site, models, mode):
    """Имя модели под режим. Списки меняются, поэтому выбираем из ответа самого сервиса."""
    if site == "gemini":
        names = [m["id"].removeprefix("models/") for m in models]
        names = [n for n in names if re.fullmatch(r"gemini-[\d.]+-flash(-lite)?(-preview)?", n)]
        lite = [n for n in names if "lite" in n]
        full = [n for n in names if "lite" not in n]
        pool = (lite or full) if mode == "fast" else (full or lite)
        return max(pool, key=lambda n: (_version(n), "preview" not in n), default=None)
    # by lozanovvv_
    if site == "openrouter":            # платные модели не берём никогда
        pool = [m["id"] for m in models if m["id"].endswith(":free")
                and "image" in (m.get("architecture") or {}).get("input_modalities", [])
                and "tools" in m.get("supported_parameters", [])]
        order = {"fast": r"nano|26b|mini", "normal": r"gemma|qwen", "smart": r"super|31b|large"}
        return next((n for n in pool if re.search(order[mode], n)), pool[0] if pool else None)
    return next((m["id"] for m in models), None)


def _jpeg(data):
    # by lozanovvv_
    """Не все сервисы читают WEBP."""
    buf = io.BytesIO()
    Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB").save(buf, "JPEG", quality=70)
    return {"type": "image_url", "image_url": {
        "url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()}}


class ApiEngine:
    def __init__(self, brain, site):
        self.brain, self.name = brain, site
        # by lozanovvv_
        self.title, self.url = SITES[site]["title"], SITES[site]["url"]
        self.http = None
        self.model = None
        self.talk = []
        self.job = None
        self.effort_ok = True

    async def connect(self):
        await self.close()
        key = keys.get(self.name) if self.name != "ollama" else "ollama"
        # by lozanovvv_
        if not key:
            raise RuntimeError("api key missing")
        self.http = httpx.AsyncClient(headers={"Authorization": f"Bearer {key}"},
                                      timeout=httpx.Timeout(120, connect=8))
        mode = self.brain.cfg["mode"]
        models = await self._models()
        self.model = choose(self.name, models, mode)
        if not self.model:
            raise RuntimeError("no suitable model")
        self.brain.on_models({m: choose(self.name, models, m) or ""
                              # by lozanovvv_
                              for m in ("fast", "normal", "smart")})
        self.talk = [{"role": "system", "content": PROMPT}]
        log.info("%s model %s", self.name, self.model)

    async def _models(self):
        if self.name == "ollama":
            root = self.url.removesuffix("/v1")
            found = []
            for m in self._good(await self.http.get(root + "/api/tags")).get("models", []):
                about = self._good(await self.http.post(root + "/api/show",
                                                        # by lozanovvv_
                                                        json={"model": m["name"]}))
                if {"vision", "tools"} <= set(about.get("capabilities", [])):
                    found.append({"id": m["name"]})
            return found
        return self._good(await self.http.get(self.url + "/models")).get("data", [])

    @staticmethod
    def _good(answer):
        """Текст ошибки сервиса без ключа и заголовков."""
        if answer.status_code >= 400:
            # by lozanovvv_
            raise RuntimeError(f"http {answer.status_code} {answer.text[:300]}")
        return answer.json()

    async def close(self):
        http, self.http = self.http, None
        if http:
            await http.aclose()

    async def interrupt(self):
        if self.job:
            # by lozanovvv_
            self.job.cancel()

    async def login(self):
        await self.connect()
        return f"{self.title} подключён."

    async def _ask(self):
        body = {"model": self.model, "messages": self.talk, "tools": [
            {"type": "function", "function": {"name": n, "description": d, "parameters": s}}
            for n, d, s in SPECS]}
        # by lozanovvv_
        effort = EFFORT.get(self.brain.cfg["think"], "low")
        if self.effort_ok:
            body["reasoning_effort"] = effort
        answer = await self.http.post(self.url + "/chat/completions", json=body)
        if answer.status_code == 400 and self.effort_ok:
            self.effort_ok = False      # эта модель не умеет менять глубину размышления
            return await self._ask()
        data = self._good(answer)
        if not data.get("choices"):
            raise RuntimeError(f"empty answer {json.dumps(data.get('error'))[:200]}")
        # by lozanovvv_
        return data["choices"][0]["message"]

    def _forget_pictures(self):
        """Старые снимки экрана не нужны и быстро съедают лимит."""
        for m in self.talk:
            if isinstance(m.get("content"), list):
                m["content"] = [{"type": "text", "text": "(old screenshot)"}
                                if c["type"] == "image_url" else c for c in m["content"]]

    async def exchange(self, content, gen, started):
        # by lozanovvv_
        b = self.brain
        b.feeds.clear()
        b.finished = ""
        self._forget_pictures()
        self.talk.append({"role": "user", "content": [
            {"type": "text", "text": c["text"]} if c["type"] == "text"
            else _jpeg(c["source"]["data"]) for c in content]})
        try:
            for n in range(ROUNDS):
                self.job = asyncio.ensure_future(self._ask())
                # by lozanovvv_
                message = await self.job
                if n == 0:
                    log.info("first token %.2fs", time.monotonic() - started)
                if b.turn:
                    b.turn.started = True
                if gen != b.generation:
                    return "", None
                # ответ возвращаем дословно: Gemini проверяет в нём свою подпись
                self.talk.append(message)
                calls = message.get("tool_calls") or []
                # by lozanovvv_
                if not calls:
                    return (b.finished or message.get("content") or "").strip(), None
                pictures = []
                for call in calls:
                    self.job = asyncio.ensure_future(self._run(call, pictures))
                    self.talk.append(await self.job)
                    if gen != b.generation:
                        return "", None
                if b.finished:          # последний шаг уже подтвердил сам себя
                    self.talk.append({"role": "assistant", "content": "ok"})
                    # by lozanovvv_
                    return b.finished, None
                if pictures:
                    self._forget_pictures()
                    self.talk.append({"role": "user", "content": pictures})
            return "", "max_turns"
        except asyncio.CancelledError:
            if gen == b.generation and not (b.turn and b.turn.restart):
                raise
            self.talk = self.talk[:1]
            return "", None
        # by lozanovvv_
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as e:
            return "", f"{type(e).__name__} {e}"
        finally:
            self.job = None

    async def _run(self, call, pictures):
        fn = call["function"]
        try:
            args = json.loads(fn.get("arguments") or "{}")
            out = await self.brain.call(fn["name"], args)
        # by lozanovvv_
        except ValueError:
            out = {"content": [{"type": "text", "text": "Arguments are not valid JSON."}]}
        text = []
        for c in out["content"]:
            if c["type"] == "text":
                text.append(c["text"])
            else:
                pictures.append(_jpeg(c["data"]))
        return {"role": "tool", "tool_call_id": call.get("id") or fn["name"],
                "content": "\n".join(text) or "Done."}
    # by lozanovvv_

    def explain(self, e):
        t = self.title
        if "api key missing" in e or "http 401" in e or "http 403" in e or "api key" in e:
            return f"{t}: нужен рабочий ключ. Настройки, «Запасные ИИ», {t}."
        if any(w in e for w in ("http 429", "http 402", "quota", "limit")):
            return f"Бесплатный лимит {t} исчерпан."
        if "no suitable model" in e:
            return "В Ollama нет модели, которая видит картинки и умеет вызывать инструменты." \
                if self.name == "ollama" else f"У {t} сейчас нет подходящей бесплатной модели."
        # by lozanovvv_
        if "connect" in e or "timeout" in e:
            return "Ollama не запущена." if self.name == "ollama" else f"Нет связи с {t}."
        if "max_turns" in e:
            return "Задача слишком длинная. Разбейте её на части."
        return ""
