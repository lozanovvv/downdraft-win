"""Claude по подписке пользователя, через Claude Code."""
import asyncio
import time

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient,
                              ResultMessage, StreamEvent, create_sdk_mcp_server, tool)

from . import config, keys
from .brain import PROMPT, SPECS
from .config import log
# by lozanovvv_

MODES = {
    "fast": {"model": "haiku", "effort": None, "thinking": {"type": "disabled"}},
    "normal": {"model": "sonnet", "effort": "low", "thinking": {"type": "disabled"}},
    "smart": {"model": "opus", "effort": "medium", "thinking": None},
}
OFF, FREE = {"type": "disabled"}, {"type": "adaptive"}


def choose(mode, think):
    # by lozanovvv_
    """Модель и глубина размышления. «Автоматически» берёт настройку самой модели."""
    out = dict(MODES[mode])
    if think == "off":
        out.update(thinking=OFF, effort=None if mode == "fast" else "low")
    elif think != "auto" and mode == "fast":        # у Haiku глубина задаётся объёмом
        out.update(thinking={"type": "enabled",
                             "budget_tokens": 2000 if think == "some" else 8000})
    elif think != "auto":
        out.update(thinking=FREE, effort="medium" if think == "some" else "high")
    return out
# by lozanovvv_


class ClaudeEngine:
    name = "claude"

    def __init__(self, brain):
        self.brain = brain
        self.access = brain.cfg["claude_access"]
        self.client = None

    # by lozanovvv_
    def _key(self):
        """Ключ API, если человек выбрал его вместо подписки."""
        if self.access != "api":
            return {}
        key = keys.get("anthropic")
        if not key:
            raise RuntimeError("api key missing")
        return {"ANTHROPIC_API_KEY": key}

    def _options(self):
        # by lozanovvv_
        mode = choose(self.brain.cfg["mode"], self.brain.cfg["think"])

        def make(name, about, schema):
            @tool(name, about, schema)
            async def run(args):
                return await self.brain.call(name, args)
            return run
        return ClaudeAgentOptions(
            tools=[], allowed_tools=[f"mcp__pc__{name}" for name, *_ in SPECS],
            mcp_servers={"pc": create_sdk_mcp_server("pc", tools=[make(*s) for s in SPECS])},
            # by lozanovvv_
            strict_mcp_config=True, setting_sources=[], system_prompt=PROMPT,
            permission_mode="dontAsk", model=mode["model"], effort=mode["effort"],
            thinking=mode["thinking"], include_partial_messages=True, max_turns=150,
            env=self._key(), cwd=str(config.BASE), max_buffer_size=20_000_000)

    async def connect(self):
        await self.close()
        client = ClaudeSDKClient(self._options())
        await client.connect()
        self.client = client
        # by lozanovvv_
        self.brain.on_models({"fast": "Haiku", "normal": "Sonnet", "smart": "Opus"})

    async def close(self):
        client, self.client = self.client, None
        if client:
            try:
                await client.disconnect()
            except Exception as e:
                log.info("disconnect: %r", e)

    # by lozanovvv_
    async def interrupt(self):
        await self.client.interrupt()

    async def login(self):
        """Окно входа Claude Code открывает login.bat, код вводит только человек."""
        if self.access == "api":        # ключ уже спрошен, входить никуда не нужно
            self._key()
            return "Ключ Claude сохранён."
        from .setup import ROOT, open_login
        await asyncio.to_thread(open_login, ROOT)
        # by lozanovvv_
        return "Вход в Claude завершён."

    async def exchange(self, content, gen, started):
        """Один запрос. Шаги выполняются, пока Клод их ещё пишет."""
        b = self.brain
        b.feeds.clear()
        b.finished = ""

        async def message():
            yield {"type": "user", "message": {"role": "user", "content": content},
                   # by lozanovvv_
                   "parent_tool_use_id": None}
        await self.client.query(message())
        reply, first, error, writing = "", True, None, None
        async for msg in self.client.receive_response():
            if isinstance(msg, StreamEvent):
                ev = msg.event
                if first:
                    log.info("first token %.2fs", time.monotonic() - started)
                    first = False
                    if b.turn:
                        # by lozanovvv_
                        b.turn.started = True
                if ev.get("type") == "message_start":
                    reply = ""
                delta = ev.get("delta", {})
                block = ev.get("content_block", {})
                if block.get("type") == "tool_use":
                    act = block.get("name", "").endswith("__act")
                    writing = b.new_feed() if act else None
                    if act:
                        b.feeds.append(writing)
                # by lozanovvv_
                if delta.get("type") == "input_json_delta" and writing \
                        and gen == b.generation:
                    writing.write(delta.get("partial_json", ""))
                    if writing.count and not writing.job:
                        log.info("first step %.2fs", time.monotonic() - started)
                        b.hands.steer.clear()
                        writing.job = asyncio.create_task(
                            asyncio.to_thread(b.hands.run, writing))
                if delta.get("type") == "text_delta":
                    reply += delta["text"]
            # by lozanovvv_
            elif isinstance(msg, AssistantMessage) and msg.error:
                error = msg.error
            elif isinstance(msg, ResultMessage):
                if msg.is_error and gen == b.generation:
                    error = f"{error or ''} {msg.result or msg.subtype}"
        for feed in b.feeds:            # вызов оборвался на полуслове
            feed.finish()
        return (b.finished or reply).strip(), error

    def explain(self, e):
        # by lozanovvv_
        if self.access == "api":
            if any(w in e for w in ("credit", "balance", "limit", "429")):
                return "Claude: закончился лимит или баланс."
            if any(w in e for w in ("api key", "authentication", "401", "403")):
                return "Claude: нужен рабочий ключ. Стрелочка у кружка, «Войти»."
        if any(w in e for w in ("authentication", "login", "log in", "401", "oauth", "api key")):
            return "Нет входа в Claude. Стрелочка у кружка, «Войти»."
        if any(w in e for w in ("limit", "429")):
            return "Лимит подписки Claude исчерпан. Быстрые команды продолжают работать."
        if "max_turns" in e:
            # by lozanovvv_
            return "Задача слишком длинная. Скажите «продолжай» или разбейте её на части."
        if any(w in e for w in ("network", "connect", "timed out", "enotfound")):
            return "Нет связи с Claude. Проверьте интернет и VPN."
        return ""
