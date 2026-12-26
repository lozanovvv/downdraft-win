"""ИИ с общим протоколом OpenAI: Gemini, DeepSeek, Grok, OpenRouter, Ollama и другие."""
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
    "deepseek": {"title": "DeepSeek", "url": "https://api.deepseek.com", "paid": True,
                 "page": "https://platform.deepseek.com/api_keys"},
    # by lozanovvv_
    "grok": {"title": "Grok", "url": "https://api.x.ai/v1", "paid": True,
             "page": "https://console.x.ai"},
    "qwen": {"title": "Qwen", "paid": True,
             "url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
             "page": "https://modelstudio.console.alibabacloud.com"},
    "kimi": {"title": "Kimi", "url": "https://api.moonshot.ai/v1", "paid": True,
             "page": "https://platform.kimi.ai"},
    "glm": {"title": "GLM", "url": "https://api.z.ai/api/paas/v4", "paid": True,
            "page": "https://z.ai/manage-apikey/apikey-list"},
    "mistral": {"title": "Mistral", "url": "https://api.mistral.ai/v1", "paid": True,
                # by lozanovvv_
                "page": "https://console.mistral.ai/api-keys"},
    "openrouter": {"title": "OpenRouter", "url": "https://openrouter.ai/api/v1",
                   "page": "https://openrouter.ai/settings/keys"},
    "ollama": {"title": "Ollama", "url": "http://127.0.0.1:11434/v1", "page": ""},
}
# Какие модели годятся: имя целиком. Только те, что видят картинки. Берётся самая новая.
FIT = {
    "grok": {"fast": r"grok-[\d.]+(-mini|-fast)?", "normal": r"grok-[\d.]+",
             "smart": r"grok-[\d.]+"},
    "qwen": {"fast": r"qwen[\d.]+-flash", "normal": r"qwen[\d.]+-flash",
             # by lozanovvv_
             "smart": r"qwen[\d.]+-max"},
    "kimi": {"fast": r"kimi-k[\d.]+-flash", "normal": r"kimi-k[\d.]+-flash",
             "smart": r"kimi-k[\d.]+(-pro)?"},
    "glm": {"fast": r"glm-[\d.]+(-flashx?|v)", "normal": r"glm-[\d.]+(-flashx?|v)",
            "smart": r"glm-5\.[4-9]|glm-[\d.]+(-flashx?|v)"},
    "mistral": {"fast": r"(mistral-small|ministral-14b)-latest", "normal": r"mistral-medium-latest",
                "smart": r"mistral-large-latest"},
}
FALLBACK = {"grok": "grok-4.7", "qwen": "qwen3.8-flash", "kimi": "kimi-k3.2-flash",
            "glm": "glm-5.3-flash", "mistral": "mistral-medium-latest"}
# by lozanovvv_
EFFORT = {"off": "minimal", "some": "medium", "deep": "high"}
ROUNDS = 80                 # предел обращений на одну просьбу


def _version(name):
    m = re.search(r"(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


def choose(site, models, mode):
    # by lozanovvv_
    """Имя модели под режим. Списки меняются, поэтому выбираем из ответа самого сервиса."""
    if site == "gemini":
        names = [m["id"].removeprefix("models/") for m in models]
        names = [n for n in names if re.fullmatch(r"gemini-[\d.]+-flash(-lite)?(-preview)?", n)]
        lite = [n for n in names if "lite" in n]
        full = [n for n in names if "lite" not in n]
        pool = (lite or full) if mode == "fast" else (full or lite)
        return max(pool, key=lambda n: (_version(n), "preview" not in n), default=None)
    if site == "openrouter":            # платные модели не берём никогда
        pool = [m["id"] for m in models if m["id"].endswith(":free")
                # by lozanovvv_
                and "image" in (m.get("architecture") or {}).get("input_modalities", [])
                and "tools" in m.get("supported_parameters", [])]
        order = {"fast": r"nano|26b|mini", "normal": r"gemma|qwen", "smart": r"super|31b|large"}
        return next((n for n in pool if re.search(order[mode], n)), pool[0] if pool else None)
    if site == "deepseek":              # картинки у DeepSeek видит только эта модель
        return "deepseek-flash"
    if site in FIT:
        names = [m["id"] for m in models]
        for wish in (mode, "normal", "fast", "smart"):
            pool = [n for n in names if re.fullmatch(FIT[site][wish], n)]
            # by lozanovvv_
            if pool:
                return max(pool, key=lambda n: (_version(n), -len(n)))
        return None
    return next((m["id"] for m in models), None)


def thinking(site, think, mode):
    """Глубина размышления: у каждого сервиса она называется по-своему."""
    quiet = think == "off" or think == "auto" and mode != "smart"
    effort = {"some": "low", "deep": "high"}.get(think, "low")
    # by lozanovvv_
    if site in ("deepseek", "glm"):
        return {"thinking": {"type": "disabled"}} if quiet else \
            {"thinking": {"type": "enabled"}, "reasoning_effort": effort}
    if site == "qwen":
        return {"enable_thinking": not quiet}
    if site in ("kimi", "grok"):        # совсем без размышления они не умеют
        return {"reasoning_effort": effort}
    if site == "mistral":
        return {}
    return {"reasoning_effort": EFFORT.get(think, "low")}
# by lozanovvv_


def _jpeg(data):
    """Не все сервисы читают WEBP."""
    buf = io.BytesIO()
    Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB").save(buf, "JPEG", quality=70)
    return {"type": "image_url", "image_url": {
        "url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()}}


# by lozanovvv_
class ApiEngine:
    def __init__(self, brain, site):
        self.brain, self.name = brain, site
        self.title, self.url = SITES[site]["title"], SITES[site]["url"]
        self.http = None
        self.model = None
        self.talk = []
        self.job = None
        self.effort_ok = True
        self.blind = False          # модель отказалась от картинок: работаем по списку кнопок
    # by lozanovvv_

    async def connect(self):
        await self.close()
        key = keys.get(self.name) if self.name != "ollama" else "ollama"
        if not key:
            raise RuntimeError("api key missing")
        self.http = httpx.AsyncClient(headers={"Authorization": f"Bearer {key}"},
                                      timeout=httpx.Timeout(120, connect=8))
        mode = self.brain.cfg["mode"]
        models = await self._models()
        # by lozanovvv_
        self.model = choose(self.name, models, mode)
        if not self.model:
            raise RuntimeError("no suitable model")
        self.brain.on_models({m: choose(self.name, models, m) or ""
                              for m in ("fast", "normal", "smart")})
        self.talk = [{"role": "system", "content": PROMPT}]
        log.info("%s model %s", self.name, self.model)

    async def _models(self):
        if self.name == "ollama":
            # by lozanovvv_
            root = self.url.removesuffix("/v1")
            found = []
            for m in self._good(await self.http.get(root + "/api/tags")).get("models", []):
                about = self._good(await self.http.post(root + "/api/show",
                                                        json={"model": m["name"]}))
                if {"vision", "tools"} <= set(about.get("capabilities", [])):
                    found.append({"id": m["name"]})
            return found
        answer = await self.http.get(self.url + "/models")
        if answer.status_code == 404 and self.name in FALLBACK:
            # by lozanovvv_
            return [{"id": FALLBACK[self.name]}]        # сервис не показывает список
        return self._good(answer).get("data", [])

    @staticmethod
    def _good(answer):
        """Текст ошибки сервиса без ключа и заголовков."""
        if answer.status_code >= 400:
            raise RuntimeError(f"http {answer.status_code} {answer.text[:300]}")
        return answer.json()

    # by lozanovvv_
    async def close(self):
        http, self.http = self.http, None
        if http:
            await http.aclose()

    async def interrupt(self):
        if self.job:
            self.job.cancel()

    async def login(self):
        # by lozanovvv_
        await self.connect()
        return f"{self.title} подключён."

    async def _ask(self):
        body = {"model": self.model, "messages": self.talk, "tools": [
            {"type": "function", "function": {"name": n, "description": d, "parameters": s}}
            for n, d, s in SPECS]}
        if self.effort_ok:
            body.update(thinking(self.name, self.brain.cfg["think"], self.brain.cfg["mode"]))
        answer = await self.http.post(self.url + "/chat/completions", json=body)
        # by lozanovvv_
        if answer.status_code in (400, 404, 415, 422):
            if not self.blind and re.search(r"image|vision|multimodal|modalit", answer.text, re.I):
                log.info("%s does not take pictures", self.model)
                self.blind = True
                self._forget_pictures()
                return await self._ask()
            if self.effort_ok:
                self.effort_ok = False      # эта модель не умеет менять глубину размышления
                return await self._ask()
        data = self._good(answer)
        # by lozanovvv_
        if not data.get("choices"):
            raise RuntimeError(f"empty answer {json.dumps(data.get('error'))[:200]}")
        return data["choices"][0]["message"]

    def _forget_pictures(self):
        """Старые снимки экрана не нужны и быстро съедают лимит."""
        for m in self.talk:
            if isinstance(m.get("content"), list):
                m["content"] = [{"type": "text", "text": "(old screenshot)"}
                                if c["type"] == "image_url" else c for c in m["content"]]
    # by lozanovvv_

    async def exchange(self, content, gen, started):
        b = self.brain
        b.feeds.clear()
        b.finished = ""
        self._forget_pictures()
        self.talk.append({"role": "user", "content": [
            {"type": "text", "text": c["text"]} if c["type"] == "text"
            else _jpeg(c["source"]["data"]) for c in content]})
        if self.blind:
            # by lozanovvv_
            self._forget_pictures()
        try:
            for n in range(ROUNDS):
                self.job = asyncio.ensure_future(self._ask())
                message = await self.job
                if n == 0:
                    log.info("first token %.2fs", time.monotonic() - started)
                if b.turn:
                    b.turn.started = True
                if gen != b.generation:
                    # by lozanovvv_
                    return "", None
                # ответ возвращаем дословно: Gemini проверяет в нём свою подпись
                self.talk.append(message)
                calls = message.get("tool_calls") or []
                if not calls:
                    return (b.finished or message.get("content") or "").strip(), None
                pictures = []
                for call in calls:
                    self.job = asyncio.ensure_future(self._run(call, pictures))
                    self.talk.append(await self.job)
                    # by lozanovvv_
                    if gen != b.generation:
                        return "", None
                if b.finished:          # последний шаг уже подтвердил сам себя
                    self.talk.append({"role": "assistant", "content": "ok"})
                    return b.finished, None
                if pictures and not self.blind:
                    self._forget_pictures()
                    self.talk.append({"role": "user", "content": pictures})
            return "", "max_turns"
        except asyncio.CancelledError:
            # by lozanovvv_
            if gen == b.generation and not (b.turn and b.turn.restart):
                raise
            self.talk = self.talk[:1]
            return "", None
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as e:
            return "", f"{type(e).__name__} {e}"
        finally:
            self.job = None

    async def _run(self, call, pictures):
        # by lozanovvv_
        fn = call["function"]
        try:
            args = json.loads(fn.get("arguments") or "{}")
            out = await self.brain.call(fn["name"], args)
        except ValueError:
            out = {"content": [{"type": "text", "text": "Arguments are not valid JSON."}]}
        text = []
        for c in out["content"]:
            if c["type"] == "text":
                text.append(c["text"])
            # by lozanovvv_
            else:
                pictures.append(_jpeg(c["data"]))
        return {"role": "tool", "tool_call_id": call.get("id") or fn["name"],
                "content": "\n".join(text) or "Done."}

    def explain(self, e):
        t = self.title
        if "api key missing" in e or "http 401" in e or "http 403" in e or "api key" in e:
            return f"{t}: нужен рабочий ключ. Настройки, «Запасные ИИ», {t}."
        if any(w in e for w in ("http 429", "http 402", "quota", "limit", "balance")):
            # by lozanovvv_
            if SITES[self.name].get("paid"):
                return f"{t}: закончился лимит или баланс."
            return f"Бесплатный лимит {t} исчерпан."
        if "no suitable model" in e:
            return "В Ollama нет модели, которая видит картинки и умеет вызывать инструменты." \
                if self.name == "ollama" else f"У {t} сейчас нет подходящей модели."
        if "connect" in e or "timeout" in e:
            return "Ollama не запущена." if self.name == "ollama" else f"Нет связи с {t}."
        if "max_turns" in e:
            return "Задача слишком длинная. Разбейте её на части."
        # by lozanovvv_
        return ""
