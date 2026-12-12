from __future__ import annotations

import asyncio
import json
import logging
import shutil
import time
from dataclasses import dataclass
from typing import Any

import websockets
from websockets.exceptions import ConnectionClosed

try:  # websockets >= 15
    from websockets.asyncio.server import serve
except ImportError:  # pragma: no cover - older websockets
    from websockets.server import serve  # type: ignore[no-redef]

from . import __version__
from .audio import Recorder
from .brain import BrainError, BrainReply, GeminiBrain, OpenCodeBrain
from .config import Config
from .cursor import CursorTracker
from .kwin_cursor import start_kwin_bridge
from .stt import Transcriber
from .tools import ToolBox
from .tts import Speaker
from .vad import StreamingVad

log = logging.getLogger("pip.server")

BYTES_PER_SECOND = 16000 * 2
MIN_UTTERANCE_SECONDS = 0.25
TALK_WINDOW_SECONDS = 0.1
TALK_CALIBRATE_WINDOWS = 10
TALK_CALIBRATE_MIN_WINDOWS = 4
TALK_CALIBRATE_TIMEOUT = 1.5
TALK_SILENCE_SECONDS = 0.8
TALK_NOTHING_SECONDS = 8.0
TALK_FOLLOWUP_SECONDS = 6.0
TALK_SPEECH_RATIO = 1.8
TALK_SPEECH_MARGIN = 6.0
TALK_FLOOR_WINDOWS = 40
TALK_MAX_SECONDS = 30.0
TALK_SPEECH_WINDOWS = 2
TALK_VAD_THRESHOLD = 0.5


@dataclass
class TalkEnd:
    heard: bool
    end_reason: str
    peak: float
    detail: str
    duration: float


class PipServer:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._clients: set[Any] = set()
        self.recorder = Recorder(
            config.audio.input_device, config.audio.highpass_hz
        )
        self.cursor = CursorTracker(config.cursor, lambda: bool(self._clients))
        self.transcriber = Transcriber(config.stt)
        self.tools = ToolBox(config.tools) if config.tools.enabled else None
        self.brain: GeminiBrain | OpenCodeBrain | None = None
        if config.brain.mode == "gemini":
            self.brain = GeminiBrain(config.gemini, self.tools)
            if not self.brain.has_api_key():
                log.warning(
                    "no Gemini API key found; set GEMINI_API_KEY or put it in %s",
                    config.gemini.api_key_file,
                )
        elif config.brain.mode == "opencode":
            self.brain = OpenCodeBrain(config.brain)
        self.speaker = Speaker(config.tts)
        self.vad: StreamingVad | None = None
        try:
            self.vad = StreamingVad()
        except Exception as error:  # pragma: no cover - depends on onnxruntime
            log.warning("Silero VAD unavailable (%s); using RMS endpointing", error)
        self._busy = False
        self._stopping = False
        self._cursor_bus: Any = None
        self._finishing = False
        self._stop_requested = False
        self._follow_up = False
        self._watcher: asyncio.Task | None = None

    # ------------------------------------------------------------------
    # WebSocket plumbing
    # ------------------------------------------------------------------
    async def _send(self, websocket: Any, payload: dict) -> None:
        try:
            await websocket.send(json.dumps(payload))
        except ConnectionClosed:
            pass

    async def _broadcast(self, payload: dict) -> None:
        if not self._clients:
            return
        message = json.dumps(payload)
        for websocket in list(self._clients):
            try:
                await websocket.send(message)
            except ConnectionClosed:
                self._clients.discard(websocket)

    async def _handler(self, websocket: Any, *args: Any) -> None:
        self._clients.add(websocket)
        log.info("plasmoid connected")
        await self._send(
            websocket,
            {"type": "hello", "backend": "pip", "version": __version__},
        )
        if self.cursor.last is not None:
            x, y = self.cursor.last
            await self._send(websocket, {"type": "cursor", "x": x, "y": y})

        try:
            async for raw in websocket:
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(message, dict):
                    await self._on_message(message)
        except ConnectionClosed:
            pass
        except Exception:
            log.exception("websocket handler failed")
        finally:
            self._clients.discard(websocket)
            log.info("plasmoid disconnected")
            if not self._clients and self.recorder.active:
                await self.recorder.stop()
                self._busy = False

    async def _on_message(self, message: dict) -> None:
        message_type = message.get("type")

        if message_type == "hello":
            await self._broadcast(
                {"type": "hello", "backend": "pip", "version": __version__}
            )
            return

        if message_type != "talk":
            return

        action = message.get("action")
        if action == "start":
            if self._busy or self._finishing or self.recorder.active:
                await self._broadcast(
                    {"type": "error", "message": "I am still thinking about the last one."}
                )
                return
            try:
                await self.recorder.start()
            except Exception as error:
                log.exception("could not start recording")
                await self._broadcast({"type": "error", "message": str(error)})
                await self._broadcast({"type": "state", "value": "idle"})
                return
            self._finishing = False
            self._stop_requested = False
            self._follow_up = bool(message.get("followUp"))
            self._watcher = asyncio.create_task(self._watch_silence())
            await self._broadcast({"type": "state", "value": "listening"})
            return

        if action == "stop":
            # Let the silence watcher make the speech/silence decision so a
            # quick second click cannot send room noise to Whisper.
            self._stop_requested = True

    # ------------------------------------------------------------------
    # Utterance pipeline
    # ------------------------------------------------------------------
    async def _finish_talk(self) -> None:
        if self._finishing or not self.recorder.active:
            return
        self._finishing = True
        self._busy = True
        try:
            pcm = await self.recorder.stop()

            if len(pcm) < MIN_UTTERANCE_SECONDS * BYTES_PER_SECOND:
                self._busy = False
                await self._broadcast({"type": "error", "message": "I barely heard that."})
                await self._broadcast({"type": "state", "value": "idle"})
                return

            await self._broadcast({"type": "state", "value": "thinking"})
            asyncio.create_task(self._process(pcm))
        except Exception:
            log.exception("could not finish the talk")
            self._busy = False
            await self._broadcast(
                {"type": "error", "message": "Something went wrong with the microphone."}
            )
            await self._broadcast({"type": "state", "value": "idle"})
        finally:
            self._finishing = False

    async def _process(self, pcm: bytes) -> None:
        try:
            text = await asyncio.to_thread(self.transcriber.transcribe, pcm)
            if not text:
                await self._broadcast(
                    {"type": "error", "message": "I didn't catch that. Say it again?"}
                )
                return

            await self._broadcast({"type": "transcript", "text": text})

            if self.config.brain.mode == "echo":
                reply = BrainReply(text=text[:400], emotion="happy")
            elif self.brain is not None:
                reply = await self.brain.reply(text)
            else:
                raise BrainError(
                    f"Unknown brain mode {self.config.brain.mode!r}. "
                    "Use 'gemini', 'opencode', or 'echo'."
                )
            await self._broadcast(
                {
                    "type": "reply",
                    "text": reply.text,
                    "emotion": reply.emotion,
                }
            )

            if self.config.tts.enabled:
                await self._broadcast({"type": "state", "value": "speaking"})
                await asyncio.to_thread(self.speaker.speak, reply.text)
        except BrainError as error:
            log.warning("brain error: %s", error)
            await self._broadcast({"type": "error", "message": str(error)})
        except Exception:
            log.exception("utterance failed")
            await self._broadcast(
                {"type": "error", "message": "My brain hiccuped. Try again?"}
            )
        finally:
            self._busy = False
            await self._broadcast({"type": "state", "value": "idle"})

    async def _start_cursor_bridge(self) -> None:
        if not self.config.cursor.enabled:
            return
        self._cursor_bus = await start_kwin_bridge(self.cursor.feed)

    async def _watch_silence(self) -> None:
        """Finish the talk as soon as the user stops speaking.

        Silero VAD scores the live microphone 32 ms at a time, which is far
        more reliable than a raw level gate in a noisy room: steady fans, music
        and Pip's own listening chirp score low, while voice scores high. Two
        speech windows in a row start the utterance; 0.8 s of non-speech after
        that sends it to the brain. If the VAD cannot load, the adaptive RMS
        detector below still works as a fallback.
        """
        if self.vad is not None:
            result = await self._detect_vad()
        else:
            result = await self._detect_rms()

        log.info(
            "talk ended (%s): peak %.0f, %s, %.1fs",
            result.end_reason,
            result.peak,
            result.detail,
            result.duration,
        )

        if not result.heard:
            # Do not send silence to Whisper; it likes to invent sentences.
            self._finishing = True
            try:
                await self.recorder.stop()
                await self._broadcast({"type": "state", "value": "idle"})
                if self._follow_up:
                    # A conversation follow-up that stayed silent just ends.
                    return
                message = (
                    "Okay, never mind."
                    if result.end_reason == "stopped"
                    else "I didn't hear anything. Try again?"
                )
                await self._broadcast({"type": "error", "message": message})
                return
            finally:
                self._finishing = False

        await self._finish_talk()

    async def _detect_vad(self) -> TalkEnd:
        assert self.vad is not None
        self.vad.reset()
        minimum_rms = float(self.config.stt.min_rms)
        nothing_limit = (
            TALK_FOLLOWUP_SECONDS if self._follow_up else TALK_NOTHING_SECONDS
        )
        started = time.monotonic()
        last = started
        recent_speech: list[bool] = []
        heard = False
        silent_for = 0.0
        peak = 0.0
        best_probability = 0.0
        end_reason = "stopped"
        log.info("talk started: Silero VAD (absolute floor %.0f)", minimum_rms)

        while self.recorder.active:
            await asyncio.sleep(TALK_WINDOW_SECONDS)
            if self._stop_requested:
                end_reason = "stopped"
                break
            now = time.monotonic()
            elapsed_step = now - last
            last = now
            probability = self.vad.feed(self.recorder.take_new_audio())
            level = self.recorder.recent_rms(TALK_WINDOW_SECONDS)
            peak = max(peak, level)

            if probability is not None:
                best_probability = max(best_probability, probability)
                is_speech = (
                    probability >= TALK_VAD_THRESHOLD and level >= minimum_rms
                )
                recent_speech.append(is_speech)
                recent_speech = recent_speech[-TALK_SPEECH_WINDOWS:]

                if is_speech:
                    silent_for = 0.0
                    if (
                        len(recent_speech) >= TALK_SPEECH_WINDOWS
                        and all(recent_speech)
                    ):
                        heard = True
                elif heard:
                    silent_for += elapsed_step
                    if silent_for >= TALK_SILENCE_SECONDS:
                        end_reason = "pause"
                        break

            if now - started >= TALK_MAX_SECONDS:
                end_reason = "time limit"
                break
            if not heard and now - started >= nothing_limit:
                end_reason = "no speech"
                break

        return TalkEnd(
            heard=heard,
            end_reason=end_reason,
            peak=peak,
            detail=f"vad peak {best_probability:.2f}",
            duration=time.monotonic() - started,
        )

    async def _detect_rms(self) -> TalkEnd:
        """Adaptive RMS endpointing, used only if the VAD is unavailable."""
        minimum_rms = float(self.config.stt.min_rms)
        nothing_limit = (
            TALK_FOLLOWUP_SECONDS if self._follow_up else TALK_NOTHING_SECONDS
        )
        started = time.monotonic()
        last = started
        first_audio: float | None = None
        calibration: list[float] = []
        history: list[float] = []
        recent_speech: list[bool] = []
        calibrated = False
        heard = False
        silent_for = 0.0
        peak = 0.0
        floor = minimum_rms
        threshold = minimum_rms
        end_reason = "stopped"
        logged = False

        while self.recorder.active:
            await asyncio.sleep(TALK_WINDOW_SECONDS)
            if self._stop_requested:
                end_reason = "stopped"
                break
            now = time.monotonic()
            elapsed_step = now - last
            last = now
            level = self.recorder.recent_rms(TALK_WINDOW_SECONDS)
            peak = max(peak, level)

            if not calibrated:
                if level > 0.0:
                    if first_audio is None:
                        first_audio = now
                    calibration.append(level)

                ready = len(calibration) >= TALK_CALIBRATE_WINDOWS or (
                    len(calibration) >= TALK_CALIBRATE_MIN_WINDOWS
                    and first_audio is not None
                    and now - first_audio >= TALK_CALIBRATE_TIMEOUT
                )
                if not ready:
                    if now - started >= nothing_limit:
                        end_reason = "no audio" if not calibration else "no speech"
                        break
                    continue

                ordered = sorted(calibration)
                floor = ordered[len(ordered) // 5]
                history = [floor]
                threshold = max(
                    minimum_rms, floor * TALK_SPEECH_RATIO + TALK_SPEECH_MARGIN
                )
                calibrated = True
                log.info(
                    "talk calibrated: room floor %.0f from %d windows, speech threshold %.0f",
                    floor,
                    len(calibration),
                    threshold,
                )

            if not logged:
                log.info(
                    "talk started: room floor %.0f, speech threshold %.0f",
                    floor,
                    threshold,
                )
                logged = True

            is_speech = level >= threshold
            recent_speech.append(is_speech)
            recent_speech = recent_speech[-TALK_SPEECH_WINDOWS:]

            if is_speech:
                silent_for = 0.0
                if len(recent_speech) >= TALK_SPEECH_WINDOWS and all(recent_speech):
                    heard = True
            elif heard:
                silent_for += elapsed_step
                if silent_for >= TALK_SILENCE_SECONDS:
                    end_reason = "pause"
                    break

            # Keep learning the room until speech starts, then freeze the
            # gate so a long sentence cannot raise Pip's own threshold.
            if not heard and not is_speech:
                history.append(level)
                if len(history) > TALK_FLOOR_WINDOWS:
                    history.pop(0)
                ordered = sorted(history)
                index = 0 if len(ordered) < 10 else len(ordered) // 10
                floor = ordered[index]
                threshold = max(
                    minimum_rms, floor * TALK_SPEECH_RATIO + TALK_SPEECH_MARGIN
                )

            if now - started >= TALK_MAX_SECONDS:
                end_reason = "time limit"
                break
            if not heard and now - started >= nothing_limit:
                end_reason = "no speech"
                break

        return TalkEnd(
            heard=heard,
            end_reason=end_reason,
            peak=peak,
            detail=f"floor {floor:.0f}, threshold {threshold:.0f}",
            duration=time.monotonic() - started,
        )

    async def _cursor_loop(self) -> None:
        async def send(position: tuple[int, int]) -> None:
            if self._clients:
                await self._broadcast(
                    {
                        "type": "cursor",
                        "x": position[0],
                        "y": position[1],
                    }
                )

        await self.cursor.run(send)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def _warmup(self) -> None:
        results = await asyncio.gather(
            asyncio.to_thread(self.transcriber.load),
            asyncio.to_thread(self.speaker.ensure_ready),
            return_exceptions=True,
        )
        labels = ("whisper", self.speaker.engine)
        for label, result in zip(labels, results):
            if isinstance(result, BaseException):
                log.warning("%s warmup failed: %s", label, result)

    async def run(self) -> None:
        log.info(
            "listening on ws://%s:%d/ws",
            self.config.server.host,
            self.config.server.port,
        )
        asyncio.create_task(self._warmup())
        asyncio.create_task(self._start_cursor_bridge())
        asyncio.create_task(self._cursor_loop())
        async with serve(
            self._handler,
            self.config.server.host,
            self.config.server.port,
            ping_interval=20,
            ping_timeout=20,
            max_size=1024 * 1024,
        ):
            await asyncio.Future()

    async def check(self) -> None:
        print(f"Backend dir : {self.config.base_dir}")
        print(f"WebSocket   : ws://{self.config.server.host}:{self.config.server.port}/ws")
        print(f"Whisper     : {self.config.stt.model} ({self.config.stt.device})")
        print(f"Whisper path: {self.config.stt.download_root}")
        print(f"Brain       : {self.config.brain.mode}")
        if isinstance(self.brain, GeminiBrain):
            key = "found" if self.brain.has_api_key() else "MISSING"
            print(f"Gemini      : {self.config.gemini.model} / key {key}")
            if self.config.gemini.fallback_models:
                print(f"Fallbacks   : {', '.join(self.config.gemini.fallback_models)}")
            print(f"Gemini key  : {self.config.gemini.api_key_file}")
        elif isinstance(self.brain, OpenCodeBrain):
            print(f"OpenCode    : {shutil.which(self.config.brain.binary) or 'MISSING'}")
            print(f"Agent       : {self.config.brain.agent} / {self.config.brain.model}")
            print(f"Workdir     : {self.config.brain.workdir}")
        print(f"parec       : {shutil.which('parec') or 'MISSING'}")
        print(f"paplay      : {shutil.which('paplay') or 'MISSING'}")
        print(f"VAD         : {'Silero (ready)' if self.vad else 'unavailable (RMS fallback)'}")
        if self.tools is not None:
            names = [item["name"] for item in self.tools.declarations()]
            print(f"Tools       : {', '.join(names) if names else 'none available'}")
        else:
            print("Tools       : disabled")
        print(f"xdotool     : {shutil.which('xdotool') or 'MISSING'}")
        engine = self.speaker.engine
        print(f"Voice       : {engine} ({' → '.join(self.speaker.fallbacks)})")
        if engine == "kokoro":
            print(
                f"Kokoro voice: {self.config.tts.kokoro_voice} "
                f"({self.config.tts.kokoro_lang}, speed {self.config.tts.kokoro_speed})"
            )
            print(f"Kokoro model: {self.speaker.kokoro_model_path}")
            print(f"Kokoro voices: {self.speaker.kokoro_voices_path}")
        elif engine == "elevenlabs":
            key = "found" if self.speaker.elevenlabs_key() else "MISSING"
            voice = self.config.tts.elevenlabs_voice_id.strip() or "MISSING"
            print(f"Voice ID    : {voice}")
            print(
                "Voice model : "
                f"{self.config.tts.elevenlabs_model} / "
                f"{self.config.tts.elevenlabs_output_format}"
            )
            print(
                f"ElevenLabs  : key {key} "
                f"({self.config.tts.elevenlabs_api_key_file})"
            )
        elif engine == "piper":
            print(f"Piper voice : {self.speaker.model_path}")

        print("\nLoading Whisper (may download the model)…")
        try:
            await asyncio.to_thread(self.transcriber.load)
            print("Whisper     : ready")
        except Exception as error:
            print(f"Whisper     : FAILED ({error})")

        print(f"Preparing {self.speaker.label}…")
        try:
            ready = await asyncio.to_thread(self.speaker.ensure_ready)
            state = "ready" if ready else "not configured (will fall back)"
            print(f"{self.speaker.label:<12}: {state}")
        except Exception as error:
            print(f"{self.speaker.label:<12}: FAILED ({error})")
