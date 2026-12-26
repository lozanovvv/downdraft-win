"""Codex по подписке ChatGPT, через codex app-server."""
import asyncio
import json
import os
import re
import time
import webbrowser

from . import __version__, config
from .brain import PROMPT, SPECS
# by lozanovvv_
from .config import log

HOME = config.BASE / "codex"        # свой вход и настройки, чужой Codex не трогаем
PREFER = {"fast": r"luna|mini|spark", "normal": r"terra", "smart": r"astra|sol"}
EFFORT = {"fast": ("none", "minimal", "low"), "normal": ("none", "minimal", "low"),
          "smart": ("medium", "low")}
THINK = {"off": ("none", "minimal", "low"), "some": ("medium", "low"),
         "deep": ("high", "medium")}
NOISE = ["item/reasoning/textDelta", "item/reasoning/summaryTextDelta",
         "item/reasoning/summaryPartAdded", "thread/tokenUsage/updated",
         # by lozanovvv_
         "thread/status/changed", "account/rateLimits/updated", "skills/changed",
         "remoteControl/status/changed", "app/list/updated"]


class NeedLogin(RuntimeError):
    def __init__(self):
        super().__init__("chatgpt login required")


def choose(models, mode, think="auto"):
    # by lozanovvv_
    """Модель и усилие под режим. Имена у OpenAI меняются, поэтому список берём у Codex."""
    usable = [m for m in models if not m.get("hidden")
              and "image" in m.get("inputModalities", ["text", "image"])]
    if not usable:
        return None, None
    found = next((m for m in usable if re.search(PREFER[mode], m["model"], re.I)), None)
    model = found or next((m for m in usable if m.get("isDefault")), usable[0])
    have = [o.get("reasoningEffort") for o in model.get("supportedReasoningEfforts", [])]
    effort = next((e for e in THINK.get(think, EFFORT[mode]) if e in have), None)
    return model["model"], effort
# by lozanovvv_


class CodexEngine:
    name, access = "codex", "plan"

    def __init__(self, brain):
        self.brain = brain
        self.proc = None
        self.wait = {}
        self.count = 0
        # by lozanovvv_
        self.thread = self.turn_id = None
        self.done = None            # завершение текущего обмена
        self.reply = ""
        self.error = None
        self.signed = None
        self.started = 0.0
        self.first = False
        self.jobs = set()
        self.model = self.effort = None

    # by lozanovvv_
    # --- связь ---
    async def _start(self):
        from .setup import codex_path
        exe = codex_path()
        if not exe:
            raise RuntimeError("codex not installed")
        HOME.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "CODEX_HOME": str(HOME)}
        self.proc = await asyncio.create_subprocess_exec(
            str(exe), "app-server", stdin=asyncio.subprocess.PIPE,
            # by lozanovvv_
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
            env=env, cwd=str(HOME), limit=64 * 1024 * 1024)
        self._task(self._read(self.proc))
        await self.ask("initialize", {
            "clientInfo": {"name": "downdraft", "title": "Downdraft", "version": __version__},
            "capabilities": {"experimentalApi": True, "optOutNotificationMethods": NOISE}})
        await self._send({"method": "initialized"})

    def _task(self, job):
        task = asyncio.ensure_future(job)
        # by lozanovvv_
        self.jobs.add(task)
        task.add_done_callback(self.jobs.discard)

    async def _send(self, message):
        self.proc.stdin.write(json.dumps(message, ensure_ascii=False).encode() + b"\n")
        await self.proc.stdin.drain()

    async def ask(self, method, params, timeout=40):
        self.count += 1
        key = self.count
        # by lozanovvv_
        answer = self.wait[key] = asyncio.get_running_loop().create_future()
        try:
            await self._send({"id": key, "method": method, "params": params})
            return await asyncio.wait_for(answer, timeout)
        finally:
            self.wait.pop(key, None)

    async def _read(self, proc):
        while line := await proc.stdout.readline():
            try:
                # by lozanovvv_
                self._take(json.loads(line))
            except Exception:
                log.exception("codex message")
        if proc is self.proc:           # программа Codex закрылась
            self.proc = None
            self.thread = None
            self.brain.ready = False
            for f in self.wait.values():
                f.done() or f.set_exception(RuntimeError("codex process closed"))
            self._finish("codex process closed")
            # by lozanovvv_
            if self.signed and not self.signed.done():
                self.signed.set_exception(RuntimeError("codex process closed"))

    def _take(self, m):
        method, params = m.get("method"), m.get("params") or {}
        if method and "id" in m:
            self._task(self._serve(m["id"], method, params))
        elif method:
            self._note(method, params)
        else:
            # by lozanovvv_
            f = self.wait.get(m.get("id"))
            if f and not f.done():
                if "error" in m:
                    f.set_exception(RuntimeError(m["error"].get("message", "codex error")))
                else:
                    f.set_result(m.get("result") or {})

    async def _serve(self, key, method, params):
        """Codex просит выполнить инструмент. Любые другие просьбы отклоняются."""
        if method != "item/tool/call" or params.get("threadId") != self.thread:
            # by lozanovvv_
            log.info("codex request declined: %s", method)
            await self._send({"id": key, "error": {"code": -32601, "message": "not supported"}})
            return
        self._alive()
        args = params.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {}
        # by lozanovvv_
        try:
            out = await self.brain.call(params["tool"], args)
        except Exception as e:
            log.exception("tool")
            out = {"content": [{"type": "text", "text": f"Tool failed: {e}"}], "is_error": True}
        items = [{"type": "inputText", "text": c["text"]} if c["type"] == "text" else
                 {"type": "inputImage", "imageUrl": f"data:{c['mimeType']};base64,{c['data']}"}
                 for c in out["content"]]
        if self.proc:
            await self._send({"id": key, "result": {
                # by lozanovvv_
                "contentItems": items, "success": not out.get("is_error", False)}})

    def _alive(self):
        if not self.first:
            self.first = True
            log.info("first token %.2fs", time.monotonic() - self.started)
            if self.brain.turn:
                self.brain.turn.started = True

    def _note(self, method, params):
        # by lozanovvv_
        if method == "account/login/completed":
            if self.signed and not self.signed.done():
                if params.get("success"):
                    self.signed.set_result(True)
                else:
                    self.signed.set_exception(
                        RuntimeError(f"login failed: {params.get('error') or ''}"))
            return
        if params.get("threadId") != self.thread:
            return
        # by lozanovvv_
        if method == "turn/started":
            self.turn_id = params["turn"]["id"]
        elif method == "item/started" and params["item"].get("type") == "agentMessage":
            self.reply = ""
        elif method == "item/agentMessage/delta":
            self._alive()
            self.reply += params.get("delta", "")
        elif method == "error" and not params.get("willRetry"):
            self.error = self._describe(params.get("error"))
        elif method == "turn/completed":
            # by lozanovvv_
            turn = params["turn"]
            if turn.get("status") == "failed":
                self.error = self._describe(turn.get("error")) or self.error or "turn failed"
            self._finish(None)

    @staticmethod
    def _describe(error):
        error = error or {}
        return f"{json.dumps(error.get('codexErrorInfo') or '')} {error.get('message', '')}".strip()

    # by lozanovvv_
    def _finish(self, error):
        if error:
            self.error = error
        self.turn_id = None
        if self.done and not self.done.done():
            self.done.set_result(None)

    # --- то, что нужно «мозгу» ---
    async def connect(self):
        if not self.proc:
            # by lozanovvv_
            await self._start()
        account = await self.ask("account/read", {"refreshToken": False})
        if (account.get("account") or {}).get("type") != "chatgpt" \
                and account.get("requiresOpenaiAuth", True):
            raise NeedLogin()
        listed = await self.ask("model/list", {"limit": 50})
        models, cfg = listed.get("data", []), self.brain.cfg
        self.model, self.effort = choose(models, cfg["mode"], cfg["think"])
        self.brain.on_models({m: choose(models, m)[0] or "" for m in PREFER})
        log.info("codex model %s, effort %s", self.model, self.effort)
        # by lozanovvv_
        new = await self.ask("thread/start", {
            "ephemeral": True, "isolatedDynamicTools": True, "environments": [],
            "model": self.model,
            "baseInstructions": PROMPT,
            "developerInstructions": "Use only the given tools to operate the PC.",
            "cwd": str(HOME), "sandbox": "read-only",
            "approvalPolicy": "never", "serviceName": "downdraft",
            "dynamicTools": [{"type": "function", "name": n, "description": d, "inputSchema": s}
                             for n, d, s in SPECS]})
        self.thread = new["thread"]["id"]
    # by lozanovvv_

    async def close(self):
        proc, self.proc, self.thread = self.proc, None, None
        if proc:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), 5)
            except (ProcessLookupError, asyncio.TimeoutError):
                pass

    # by lozanovvv_
    async def interrupt(self):
        for _ in range(40):             # просьба могла ещё не получить номер
            if self.turn_id or not self.done or self.done.done():
                break
            await asyncio.sleep(0.05)
        if self.turn_id:
            await self.ask("turn/interrupt",
                           {"threadId": self.thread, "turnId": self.turn_id}, 10)

    async def login(self):
        # by lozanovvv_
        """Вход в браузере. Пароль видит только сайт OpenAI."""
        if not self.proc:
            await self._start()
        self.signed = asyncio.get_running_loop().create_future()
        link = await self.ask("account/login/start", {"type": "chatgpt"})
        if not link["authUrl"].startswith("https://auth.openai.com/"):
            raise RuntimeError("login failed: unexpected address")
        webbrowser.open(link["authUrl"])
        try:
            await asyncio.wait_for(self.signed, 300)
        # by lozanovvv_
        except asyncio.TimeoutError:
            await self.ask("account/login/cancel", {"loginId": link["loginId"]})
            raise RuntimeError("login failed: time is over") from None
        return "Вход в ChatGPT выполнен. Codex готов."

    async def exchange(self, content, gen, started):
        """Один запрос к Codex."""
        b = self.brain
        b.feeds.clear()
        b.finished = ""
        # by lozanovvv_
        self.reply, self.error, self.first, self.started = "", None, False, started
        self.done = asyncio.get_running_loop().create_future()
        items = [{"type": "text", "text": c["text"]} if c["type"] == "text" else
                 {"type": "image", "url": f"data:{c['source']['media_type']};base64,"
                                          f"{c['source']['data']}"} for c in content]
        params = {"threadId": self.thread, "input": items}
        if self.effort:
            params["effort"] = self.effort
        answer = await self.ask("turn/start", params)
        if not self.done.done():
            # by lozanovvv_
            self.turn_id = answer["turn"]["id"]
        await self.done
        error = self.error if gen == b.generation else None
        return (b.finished or self.reply).strip(), error

    @staticmethod
    def explain(e):
        if "login failed" in e:
            return "Вход в ChatGPT не завершён. Повторите: стрелочка у кружка, «Войти»."
        if any(w in e for w in ("login", "unauthorized", "401")):
            # by lozanovvv_
            return "Нет входа в ChatGPT. Стрелочка у кружка, «Войти»."
        if any(w in e for w in ("limitexceeded", "usage limit", "429")):
            return "Лимит Codex исчерпан. Быстрые команды продолжают работать."
        if "not installed" in e:
            return "Codex не установлен. Выберите его в настройках ещё раз, программа скачает его."
        if any(w in e for w in ("connection", "disconnected", "stream", "timed out", "network")):
            return "Нет связи с Codex. Проверьте интернет и VPN."
        if "process closed" in e:
            return "Codex закрылся. Повторите команду, программа запустит его заново."
        return ""
