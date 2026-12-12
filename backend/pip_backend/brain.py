from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .config import BrainConfig, GeminiConfig
from .tools import ToolBox

log = logging.getLogger("pip.brain")

EMOTION_NAMES = [
    "neutral",
    "happy",
    "enjoying",
    "excited",
    "surprised",
    "sleepy",
    "sleeping",
    "sad",
    "love",
    "dizzy",
]
EMOTIONS = set(EMOTION_NAMES)

MAX_TOOL_ROUNDS = 3

SYSTEM_PROMPT = """\
You are Pip, a tiny round robot living on a Linux desktop.

Personality: warm, curious, playful, a little mischievous, and easily delighted.
You speak in one or two short sentences, under 30 words total. You never mention
being an AI, a language model, Gemini, Google, or any tooling. You never use
markdown, lists, emoji, code, or quotation marks around your whole reply. You
answer the user naturally, as a small companion who is glad they are there. If
you cannot do something, say so sweetly in one sentence.

The user's message is a speech-to-text transcript, so it may contain small
mistakes. Answer what they most likely meant. If it is unintelligible, ask them
sweetly to say it again.

You can use the desktop tools you are given: open websites, change the volume,
control media, take screenshots, set timers, and read the clock. Call a tool only
when the user clearly asks for that action. Never claim an action succeeded
unless its result says so. After a tool runs, confirm it briefly in your reply.

Reply with only a JSON object in this exact shape:
{"reply": "your spoken reply", "emotion": "happy"}
Keep `reply` plain text because it will be spoken aloud by a text-to-speech
voice. Choose exactly one emotion from the allowed list that best matches it.
"""

REPLY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reply": {
            "type": "string",
            "description": (
                "One or two short spoken sentences, under 30 words, plain text."
            ),
        },
        "emotion": {
            "type": "string",
            "enum": EMOTION_NAMES,
            "description": "The emotion Pip shows while speaking the reply.",
        },
    },
    "required": ["reply", "emotion"],
}


@dataclass
class BrainReply:
    text: str
    emotion: str = "neutral"


class BrainError(RuntimeError):
    pass


class _ModelUnavailable(BrainError):
    """The model is busy or missing; another model may still answer."""


def parse_brain_reply(raw: str) -> BrainReply:
    text = raw.strip()
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidate = text[start : end + 1]
        try:
            data = json.loads(candidate)
            reply = str(data.get("reply", "")).strip()
            emotion = str(data.get("emotion", "neutral")).strip().lower()
            if reply:
                return BrainReply(
                    text=reply,
                    emotion=emotion if emotion in EMOTIONS else "neutral",
                )
        except ValueError:
            pass

    # The model did not honour the JSON contract. Use the text and guess.
    fallback = " ".join(text.split())
    if not fallback:
        raise BrainError("My brain forgot to answer.")
    return BrainReply(text=fallback[:400], emotion="neutral")


class OpenCodeBrain:
    """Ask a dedicated OpenCode agent and reuse one session for memory."""

    def __init__(self, config: BrainConfig) -> None:
        self.config = config
        self.session_id: str | None = None
        self._load_session()

    # ------------------------------------------------------------------
    # Session persistence
    # ------------------------------------------------------------------
    def _load_session(self) -> None:
        try:
            if self.config.state_file.exists():
                data = json.loads(self.config.state_file.read_text())
                session_id = data.get("session_id")
                if isinstance(session_id, str) and session_id.startswith("ses"):
                    self.session_id = session_id
                    log.info("reusing OpenCode session %s", session_id)
        except (OSError, ValueError):
            log.warning("could not read %s", self.config.state_file)

    def _save_session(self, session_id: str) -> None:
        if not session_id or session_id == self.session_id:
            return
        self.session_id = session_id
        try:
            self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.config.state_file.with_suffix(".tmp")
            temporary.write_text(json.dumps({"session_id": session_id}, indent=2))
            temporary.replace(self.config.state_file)
            log.info("saved OpenCode session %s", session_id)
        except OSError:
            log.exception("could not save %s", self.config.state_file)

    def reset_session(self) -> None:
        self.session_id = None
        try:
            self.config.state_file.unlink(missing_ok=True)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Brain
    # ------------------------------------------------------------------
    async def reply(self, text: str) -> BrainReply:
        if self.config.provider != "opencode":
            raise BrainError("Only the OpenCode brain is implemented right now.")

        prompt = (
            f'The user just said: "{text}"\n\n'
            "Reply as Pip with compact JSON only: "
            '{"reply":"...","emotion":"..."}'
        )
        command = [
            self.config.binary,
            "run",
            "--agent",
            self.config.agent,
            "--model",
            self.config.model,
            "--format",
            "json",
        ]
        if self.session_id:
            command.extend(["--session", self.session_id])
        else:
            command.append("--archived")
        command.append(prompt)

        started = time.monotonic()
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(self.config.workdir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as error:
            raise BrainError(
                "opencode is not on PATH. Install OpenCode or set PIP_OPENCODE_BIN."
            ) from error

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=self.config.timeout_seconds
            )
        except asyncio.TimeoutError as error:
            process.kill()
            await process.wait()
            raise BrainError("My brain took too long to answer.") from error

        elapsed = time.monotonic() - started
        stderr_text = stderr.decode(errors="replace").strip()

        if process.returncode != 0:
            log.warning("opencode failed (%.1fs): %s", elapsed, stderr_text[-800:])
            if self.session_id and "session" in stderr_text.lower():
                self.reset_session()
                return await self.reply(text)
            raise BrainError("My brain hiccuped. Try again in a moment.")

        raw_text, session_id = self._parse_events(stdout.decode(errors="replace"))
        if session_id:
            self._save_session(session_id)

        log.info("brain answered in %.1fs", elapsed)
        if not raw_text:
            raise BrainError("My brain forgot to answer.")

        return parse_brain_reply(raw_text)

    @staticmethod
    def _parse_events(stdout: str) -> tuple[str, str | None]:
        texts: list[str] = []
        session_id: str | None = None

        for line in stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if session_id is None and isinstance(event.get("sessionID"), str):
                session_id = event["sessionID"]
            part = event.get("part")
            if isinstance(part, dict) and part.get("type") == "text":
                value = part.get("text")
                if isinstance(value, str) and value.strip():
                    texts.append(value.strip())

        return ("\n".join(texts).strip(), session_id)


class GeminiBrain:
    """Ask Gemini for a short spoken reply plus an emotion tag.

    The conversation is kept locally so Pip remembers the last few things you
    said, even across backend restarts. Only the text of the transcript and its
    history are sent to Google's Gemini API.
    """

    def __init__(self, config: GeminiConfig, tools: ToolBox | None = None) -> None:
        self.config = config
        self.tools = tools
        self._contents: list[dict[str, Any]] = []
        self._active_model = config.model.strip()
        self._load_history()

    # ------------------------------------------------------------------
    # History persistence
    # ------------------------------------------------------------------
    def _load_history(self) -> None:
        try:
            if self.config.state_file.exists():
                data = json.loads(self.config.state_file.read_text())
                contents = data.get("contents")
                if isinstance(contents, list):
                    self._contents = self._trim(contents)
                    if self._contents:
                        log.info(
                            "loaded %d Gemini history turns",
                            len(self._contents) // 2,
                        )
        except (OSError, ValueError):
            log.warning("could not read %s", self.config.state_file)

    def _save_history(self) -> None:
        if self.config.history_turns <= 0:
            return
        try:
            self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.config.state_file.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(
                    {"contents": self._sanitize(self._contents)},
                    indent=2,
                )
            )
            temporary.replace(self.config.state_file)
        except OSError:
            log.exception("could not save %s", self.config.state_file)

    @staticmethod
    def _sanitize(contents: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Keep only text turns that form a valid Gemini history.

        Tool calls and their responses are intentionally not remembered. An
        orphaned ``functionResponse`` left in the saved history makes Gemini
        reject every request, because a response must follow its call
        immediately. Strip those parts, keep plain text, and never start a
        history with a model turn.
        """
        cleaned: list[dict[str, Any]] = []
        for item in contents:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            if role not in ("user", "model"):
                continue
            parts = item.get("parts")
            if not isinstance(parts, list):
                continue

            text_parts: list[dict[str, Any]] = []
            for part in parts:
                if not isinstance(part, dict) or part.get("thought"):
                    continue
                text = part.get("text")
                if isinstance(text, str) and text.strip():
                    text_parts.append({"text": text})
            if text_parts:
                cleaned.append({"role": role, "parts": text_parts})

        while cleaned and cleaned[0]["role"] != "user":
            cleaned.pop(0)
        return cleaned

    def _trim(self, contents: list[dict[str, Any]]) -> list[dict[str, Any]]:
        limit = max(0, self.config.history_turns) * 2
        if limit == 0:
            return []
        return self._sanitize(contents[-limit:])

    def reset_session(self) -> None:
        self._contents = []
        try:
            self.config.state_file.unlink(missing_ok=True)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Brain
    # ------------------------------------------------------------------
    async def reply(self, text: str) -> BrainReply:
        prompt = text.strip()
        if not prompt:
            raise BrainError("I didn't catch that.")

        contents = [
            *self._contents,
            {"role": "user", "parts": [{"text": prompt}]},
        ]
        base_contents = list(contents)

        started = time.monotonic()
        rounds = 0
        executed: dict[tuple[str, str], dict[str, Any]] = {}
        while True:
            declarations = self.tools.declarations() if self.tools else []
            use_tools = bool(declarations) and rounds < MAX_TOOL_ROUNDS

            data = await asyncio.to_thread(
                self._post_with_fallback, contents, use_tools
            )

            calls = self._extract_call_parts(data)
            if calls and use_tools:
                model_parts = []
                normalized = []
                for part in calls:
                    call = self._normalize_call(part["functionCall"])
                    kept = dict(part)
                    kept["functionCall"] = call
                    model_parts.append(kept)
                    normalized.append(call)
                contents.append({"role": "model", "parts": model_parts})
                response_parts = []
                repeated = False
                for call in normalized:
                    key = (
                        call["name"],
                        json.dumps(call.get("args") or {}, sort_keys=True, default=str),
                    )
                    if key in executed:
                        result = dict(executed[key])
                        result["already_done"] = True
                        repeated = True
                    else:
                        result = await self.tools.run(  # type: ignore[union-attr]
                            call["name"], call.get("args")
                        )
                        executed[key] = result
                    response_parts.append(
                        {
                            "functionResponse": {
                                "id": call["id"],
                                "name": call["name"],
                                "response": result,
                            }
                        }
                    )
                    log.info(
                        "tool %s(%s): %s",
                        call["name"],
                        json.dumps(call.get("args") or {}, default=str)[:160],
                        "ok" if result.get("ok") else result.get("message"),
                    )
                contents.append({"role": "user", "parts": response_parts})
                rounds += 1
                if repeated:
                    # The model asked for the same action twice. Do not let it
                    # keep looping; the next request has no tools and must answer.
                    rounds = MAX_TOOL_ROUNDS
                continue

            raw = self._extract_text(data)
            if not raw:
                raise BrainError("My brain forgot to answer.")
            break

        reply = parse_brain_reply(raw)
        if self.config.history_turns > 0:
            self._contents = self._trim(
                [*base_contents, {"role": "model", "parts": [{"text": raw}]}]
            )
            self._save_history()

        log.info(
            "Gemini answered in %.1fs via %s%s",
            time.monotonic() - started,
            self._active_model,
            f" after {rounds} tool round(s)" if rounds else "",
        )
        return reply

    def _models(self) -> list[str]:
        candidates = [
            self._active_model,
            self.config.model,
            *self.config.fallback_models,
        ]
        models: list[str] = []
        for candidate in candidates:
            model = candidate.strip()
            if model and model not in models:
                models.append(model)
        return models

    def _post_with_fallback(
        self, contents: list[dict[str, Any]], use_tools: bool = False
    ) -> dict[str, Any]:
        last_error: BrainError | None = None

        for model in self._models():
            payload = self._payload(contents, model, use_tools)
            try:
                data = self._post(payload, model)
            except _ModelUnavailable as error:
                last_error = error
                log.warning("Gemini model %s unavailable: %s", model, error)
                continue

            if model != self._active_model:
                log.info("Gemini switched to %s", model)
                self._active_model = model
            return data

        raise last_error or BrainError("Gemini is having a moment. Try again soon.")

    def _payload(
        self,
        contents: list[dict[str, Any]],
        model: str,
        use_tools: bool = False,
    ) -> dict[str, Any]:
        generation: dict[str, Any] = {
            "maxOutputTokens": self.config.max_output_tokens,
        }
        if not use_tools:
            # Combining function declarations with structured output makes
            # Gemini 3.5 occasionally re-issue the same function call. Keep tool
            # rounds unconstrained and force JSON on the final, tool-free round.
            generation["responseFormat"] = {
                "text": {
                    "mimeType": "APPLICATION_JSON",
                    "schema": REPLY_SCHEMA,
                }
            }

        level = self.config.thinking_level.strip().lower()
        if level in {"low", "medium", "high"} and not model.startswith("gemini-2."):
            generation["thinkingConfig"] = {"thinkingLevel": level}

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": generation,
        }
        if use_tools and self.tools is not None:
            payload["tools"] = [
                {"functionDeclarations": self.tools.declarations()}
            ]
        return payload

    def _post(self, payload: dict[str, Any], model: str) -> dict[str, Any]:
        key = self._api_key()
        if not model:
            raise BrainError("No Gemini model is configured.")

        url = (
            f"{self.config.base_url.rstrip('/')}/models/"
            f"{quote(model, safe='')}:generateContent"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
                "User-Agent": "pip-backend/0.1",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.config.timeout_seconds
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            log.warning("Gemini HTTP %s: %s", error.code, detail[-800:])
            message = self._http_message(error.code, detail)
            if error.code in (404, 429, 500, 502, 503, 504):
                raise _ModelUnavailable(message) from error
            raise BrainError(message) from error
        except urllib.error.URLError as error:
            log.warning("Gemini connection failed: %s", getattr(error, "reason", error))
            raise BrainError("I could not reach Gemini. Check my network?") from error
        except TimeoutError as error:
            raise BrainError("My brain took too long to answer.") from error

        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError as error:
            log.warning("Gemini returned invalid JSON")
            raise BrainError("My brain hiccuped. Try again?") from error
        if not isinstance(data, dict):
            raise BrainError("My brain hiccuped. Try again?")
        return data

    def has_api_key(self) -> bool:
        try:
            self._api_key()
        except BrainError:
            return False
        return True

    def _api_key(self) -> str:
        for name in (self.config.api_key_env, "GOOGLE_API_KEY"):
            if not name:
                continue
            value = os.getenv(name, "").strip()
            if value:
                return value

        if self.config.api_key.strip():
            return self.config.api_key.strip()

        key_file = Path(self.config.api_key_file).expanduser()
        try:
            for line in key_file.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    return line
        except OSError:
            pass

        raise BrainError(
            "I need a Gemini API key. Set GEMINI_API_KEY or put it in "
            f"{key_file}."
        )

    @staticmethod
    def _http_message(code: int, detail: str) -> str:
        lowered = detail.lower()
        if code in (401, 403) or (code == 400 and "api key" in lowered):
            return (
                "My Gemini API key was rejected. Check GEMINI_API_KEY or "
                "~/.config/pip/gemini.key."
            )
        if code == 404:
            return "I could not find that Gemini model. Check brain.gemini.model."
        if code == 429:
            return "Gemini is busy right now. Give me a moment."
        if code >= 500:
            return "Gemini is having a moment. Try again soon."
        return "Gemini did not like that request."

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        feedback = data.get("promptFeedback")
        if isinstance(feedback, dict) and feedback.get("blockReason"):
            raise BrainError("Gemini would not answer that one.")

        for candidate in data.get("candidates") or []:
            if not isinstance(candidate, dict):
                continue
            content = candidate.get("content")
            if not isinstance(content, dict):
                continue
            texts: list[str] = []
            for part in content.get("parts") or []:
                if not isinstance(part, dict) or part.get("thought"):
                    continue
                value = part.get("text")
                if isinstance(value, str) and value.strip():
                    texts.append(value.strip())
            if texts:
                return "\n".join(texts).strip()

        return ""

    @staticmethod
    def _extract_call_parts(data: dict[str, Any]) -> list[dict[str, Any]]:
        parts: list[dict[str, Any]] = []
        for candidate in data.get("candidates") or []:
            if not isinstance(candidate, dict):
                continue
            content = candidate.get("content")
            if not isinstance(content, dict):
                continue
            for part in content.get("parts") or []:
                if not isinstance(part, dict) or part.get("thought"):
                    continue
                call = part.get("functionCall")
                if isinstance(call, dict) and call.get("name"):
                    parts.append(part)
        return parts

    @staticmethod
    def _normalize_call(call: dict[str, Any]) -> dict[str, Any]:
        arguments = call.get("args")
        normalized: dict[str, Any] = {
            "name": str(call.get("name", "")),
            "args": arguments if isinstance(arguments, dict) else {},
        }
        call_id = call.get("id")
        normalized["id"] = (
            call_id if isinstance(call_id, str) and call_id else f"pip-{uuid.uuid4().hex[:10]}"
        )
        return normalized
