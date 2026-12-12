from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote, urlparse

import numpy as np

from .config import TtsConfig

if TYPE_CHECKING:
    from kokoro_onnx import Kokoro

log = logging.getLogger("pip.tts")

ENGINES = {"kokoro", "elevenlabs", "piper", "espeak"}


class Speaker:
    """Pip's voice: Kokoro, ElevenLabs, Piper, or espeak-ng, with fallbacks."""

    def __init__(self, config: TtsConfig) -> None:
        self.config = config
        self._ready = False
        self._kokoro: Kokoro | None = None
        self._lock = threading.Lock()
        self._warned_missing_key = False

    # ------------------------------------------------------------------
    # Configuration and readiness
    # ------------------------------------------------------------------

    @property
    def engine(self) -> str:
        engine = self.config.engine.strip().lower()
        if engine in ENGINES:
            return engine
        log.warning("unknown TTS engine %r, using piper", engine)
        return "piper"

    @property
    def label(self) -> str:
        return {
            "kokoro": "Kokoro",
            "elevenlabs": "ElevenLabs",
            "piper": "Piper",
            "espeak": "espeak-ng",
        }[self.engine]

    @property
    def fallbacks(self) -> tuple[str, ...]:
        engine = self.engine
        if engine == "kokoro":
            return ("Kokoro", "Piper", "espeak-ng")
        if engine == "elevenlabs":
            return ("ElevenLabs", "Piper", "espeak-ng")
        if engine == "piper":
            return ("Piper", "espeak-ng")
        return ("espeak-ng",)

    @property
    def model_path(self) -> Path:
        return self.config.voice_dir / f"{self.config.voice}.onnx"

    @property
    def config_path(self) -> Path:
        return self.config.voice_dir / f"{self.config.voice}.onnx.json"

    @staticmethod
    def _url_filename(url: str) -> str:
        name = Path(urlparse(url).path).name
        if not name:
            raise RuntimeError(f"cannot read a file name from {url!r}")
        return name

    @property
    def kokoro_model_path(self) -> Path:
        return self.config.kokoro_model_dir / self._url_filename(
            self.config.kokoro_model_url
        )

    @property
    def kokoro_voices_path(self) -> Path:
        return self.config.kokoro_model_dir / self._url_filename(
            self.config.kokoro_voices_url
        )

    def elevenlabs_key(self) -> str:
        for name in ("ELEVENLABS_API_KEY", "XI_API_KEY"):
            value = (os.getenv(name) or "").strip()
            if value:
                return value

        if self.config.elevenlabs_api_key.strip():
            return self.config.elevenlabs_api_key.strip()

        key_file = Path(self.config.elevenlabs_api_key_file).expanduser()
        try:
            for line in key_file.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    return line
        except FileNotFoundError:
            pass
        except OSError as error:
            log.warning("could not read %s: %s", key_file, error)
        return ""

    def ensure_ready(self) -> bool:
        if not self.config.enabled:
            return False

        engine = self.engine
        if engine == "kokoro":
            return self._ensure_kokoro()

        if engine == "elevenlabs":
            if not self.elevenlabs_key():
                if not self._warned_missing_key:
                    log.warning(
                        "no ElevenLabs API key; set ELEVENLABS_API_KEY or %s",
                        self.config.elevenlabs_api_key_file,
                    )
                    self._warned_missing_key = True
                return False
            if not self.config.elevenlabs_voice_id.strip():
                log.warning(
                    "tts.elevenlabs.voice_id is empty; run `./run.sh --voices` "
                    "to list the voice IDs on your account"
                )
                return False
            return True

        if engine == "espeak":
            return shutil.which("espeak-ng") is not None or shutil.which("espeak") is not None

        return self._ensure_piper()

    def _piper_binary(self) -> str | None:
        if self.config.piper_binary:
            candidate = Path(self.config.piper_binary).expanduser()
            if candidate.exists():
                return str(candidate)
        sibling = Path(sys.executable).with_name("piper")
        if sibling.exists():
            return str(sibling)
        return shutil.which("piper")

    def _ensure_piper(self) -> bool:
        if self._ready:
            return True

        with self._lock:
            if self._ready:
                return True

            binary = self._piper_binary()
            if binary is None:
                log.warning("piper is not installed; falling back to espeak-ng")
                return False

            if not self.model_path.exists() or not self.config_path.exists():
                log.info("downloading Piper voice %s (one time, ~60 MB)", self.config.voice)
                self.config.voice_dir.mkdir(parents=True, exist_ok=True)
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "piper_tts.download_voices",
                        "--download-dir",
                        str(self.config.voice_dir),
                        self.config.voice,
                    ],
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                if result.returncode != 0:
                    log.error("voice download failed: %s", result.stderr.strip()[-500:])
                    return False

            self._ready = True
            log.info("Piper voice ready: %s", self.model_path)
            return True

    def _ensure_kokoro(self) -> bool:
        if self._kokoro is not None:
            return True

        with self._lock:
            if self._kokoro is not None:
                return True

            try:
                from kokoro_onnx import Kokoro
            except ImportError as error:
                log.warning("kokoro-onnx is not installed: %s", error)
                return False

            try:
                self._download_if_missing(
                    self.config.kokoro_model_url, self.kokoro_model_path
                )
                self._download_if_missing(
                    self.config.kokoro_voices_url, self.kokoro_voices_path
                )
            except Exception as error:
                log.error("Kokoro download failed: %s", error)
                return False

            try:
                kokoro = Kokoro(
                    str(self.kokoro_model_path), str(self.kokoro_voices_path)
                )
            except Exception as error:
                log.error("could not load Kokoro: %s", error)
                return False

            voices = kokoro.get_voices()
            if self.config.kokoro_voice not in voices:
                log.error(
                    "unknown Kokoro voice %r; available: %s",
                    self.config.kokoro_voice,
                    ", ".join(voices),
                )
                return False

            self._kokoro = kokoro
            log.info(
                "Kokoro voice ready: %s (%s)",
                self.config.kokoro_voice,
                self.kokoro_model_path,
            )
            return True

    def _download_if_missing(self, url: str, destination: Path) -> None:
        if destination.exists():
            return

        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(f"{destination.name}.part")
        log.info("downloading %s (one time)", destination.name)
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "pip-backend/0.1"}
            )
            with urllib.request.urlopen(
                request, timeout=self.config.kokoro_timeout_seconds
            ) as response, temporary.open("wb") as handle:
                shutil.copyfileobj(response, handle)
            temporary.replace(destination)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        log.info(
            "saved %s (%.0f MB)",
            destination,
            destination.stat().st_size / 1_000_000,
        )

    # ------------------------------------------------------------------
    # Speech
    # ------------------------------------------------------------------

    def speak(self, text: str) -> None:
        if not self.config.enabled or not text.strip():
            return

        started = time.monotonic()
        for engine in self._attempts():
            try:
                if engine == "kokoro":
                    self._speak_kokoro(text)
                elif engine == "elevenlabs":
                    self._speak_elevenlabs(text)
                elif engine == "piper":
                    self._speak_piper(text)
                else:
                    self._speak_espeak(text)
            except Exception as error:
                log.warning("%s speech failed: %s", self.label_for(engine), error)
                continue

            log.info(
                "spoke with %s in %.1fs", self.label_for(engine), time.monotonic() - started
            )
            return

        log.error("no voice could speak the reply")

    def _attempts(self) -> tuple[str, ...]:
        engine = self.engine
        if engine == "kokoro":
            return ("kokoro", "piper", "espeak")
        if engine == "elevenlabs":
            if self.ensure_ready():
                return ("elevenlabs", "piper", "espeak")
            return ("piper", "espeak")
        if engine == "piper":
            return ("piper", "espeak")
        return ("espeak",)

    @staticmethod
    def label_for(engine: str) -> str:
        return {
            "kokoro": "Kokoro",
            "elevenlabs": "ElevenLabs",
            "piper": "Piper",
            "espeak": "espeak-ng",
        }[engine]

    # -- Kokoro --------------------------------------------------------

    def kokoro_voices(self) -> list[str]:
        if not self._ensure_kokoro():
            raise RuntimeError("Kokoro is not ready")
        assert self._kokoro is not None
        return self._kokoro.get_voices()

    def _speak_kokoro(self, text: str) -> None:
        if not self._ensure_kokoro():
            raise RuntimeError("Kokoro is not ready")
        assert self._kokoro is not None

        samples, rate = self._kokoro.create(
            text,
            voice=self.config.kokoro_voice,
            speed=self.config.kokoro_speed,
            lang=self.config.kokoro_lang,
        )
        if samples is None or len(samples) == 0:
            raise RuntimeError("Kokoro returned no audio")

        gain = min(1.0, max(0.0, float(self.config.volume)))
        pcm = np.clip(np.asarray(samples, dtype=np.float32) * gain, -1.0, 1.0)
        frames = (pcm * 32767.0).astype("<i2").tobytes()

        temporary = tempfile.NamedTemporaryFile(
            prefix="pip-speech-", suffix=".wav", delete=False
        )
        temporary.close()
        path = Path(temporary.name)
        try:
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(int(rate))
                output.writeframes(frames)
            self._play(path)
        finally:
            path.unlink(missing_ok=True)

    # -- ElevenLabs ----------------------------------------------------

    def _speak_elevenlabs(self, text: str) -> None:
        api_key = self.elevenlabs_key()
        if not api_key:
            raise RuntimeError(
                f"ElevenLabs API key missing; see {self.config.elevenlabs_api_key_file}"
            )

        voice_id = self.config.elevenlabs_voice_id.strip()
        if not voice_id:
            raise RuntimeError("tts.elevenlabs.voice_id is not configured")

        output_format = self.config.elevenlabs_output_format.strip().lower()
        if not output_format.startswith("pcm_"):
            raise RuntimeError(
                f"tts.elevenlabs.output_format must be pcm_* (got {output_format!r})"
            )
        try:
            rate = int(output_format.split("_", 1)[1])
        except ValueError as error:
            raise RuntimeError(f"cannot read a sample rate from {output_format!r}") from error

        voice_settings: dict[str, object] = {
            "stability": self.config.elevenlabs_stability,
            "similarity_boost": self.config.elevenlabs_similarity_boost,
            "style": self.config.elevenlabs_style,
            "use_speaker_boost": self.config.elevenlabs_speaker_boost,
        }
        if abs(self.config.elevenlabs_speed - 1.0) > 0.001:
            voice_settings["speed"] = self.config.elevenlabs_speed

        payload = {
            "text": text,
            "model_id": self.config.elevenlabs_model,
            "voice_settings": voice_settings,
        }
        url = (
            f"{self.config.elevenlabs_base_url}"
            f"/text-to-speech/{quote(voice_id, safe='')}/stream"
            f"?output_format={quote(output_format, safe='')}"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/pcm",
                "User-Agent": "pip-backend/0.1",
            },
            method="POST",
        )

        timeout = max(5.0, float(self.config.elevenlabs_timeout_seconds))
        try:
            response = urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            raise RuntimeError(self._http_error(error)) from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"could not reach ElevenLabs: {error.reason}") from error

        with response:
            self._stream_pcm(response, rate)

    @staticmethod
    def _http_error(error: urllib.error.HTTPError) -> str:
        detail = ""
        try:
            raw = error.read().decode("utf-8", "replace")[:600]
        except Exception:
            raw = ""
        try:
            parsed = json.loads(raw)
        except ValueError:
            detail = raw.strip()
        else:
            if isinstance(parsed, dict):
                detail = parsed.get("detail", "")
                if isinstance(detail, dict):
                    detail = detail.get("message") or detail.get("status") or ""
            detail = str(detail).strip()
        suffix = f": {detail}" if detail else ""
        return f"ElevenLabs HTTP {error.code}{suffix}"

    def _stream_pcm(self, response, rate: int) -> None:
        player = self._pcm_player(rate)
        if player is None:
            raise RuntimeError("no PCM player found (pacat, pw-cat, or ffplay)")

        executable, arguments = player
        process = subprocess.Popen(
            [executable, *arguments],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        failure: RuntimeError | None = None
        received = 0
        code = 0
        try:
            assert process.stdin is not None
            reader = getattr(response, "read1", response.read)
            while True:
                chunk = reader(16384)
                if not chunk:
                    break
                process.stdin.write(chunk)
                received += len(chunk)
            process.stdin.close()
        except BrokenPipeError:
            failure = RuntimeError(f"{executable} stopped before the audio ended")
        finally:
            if failure is not None and process.poll() is None:
                process.kill()
            try:
                code = process.wait(timeout=120)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                failure = RuntimeError(f"{executable} did not finish playing")

        if failure is not None:
            raise failure
        if received == 0:
            raise RuntimeError("ElevenLabs returned no audio")
        if code != 0:
            raise RuntimeError(f"{executable} exited with status {code}")

    def _pcm_player(self, rate: int) -> tuple[str, list[str]] | None:
        volume = min(1.0, max(0.0, float(self.config.volume)))
        candidates = (
            (
                "pacat",
                [
                    "--raw",
                    "--rate",
                    str(rate),
                    "--channels",
                    "1",
                    "--format",
                    "s16le",
                    "--latency-msec",
                    "60",
                    f"--volume={round(volume * 65536)}",
                ],
            ),
            (
                "pw-cat",
                [
                    "--playback",
                    "--raw",
                    "--rate",
                    str(rate),
                    "--channels",
                    "1",
                    "--format",
                    "s16",
                    "--latency",
                    "60ms",
                    "--volume",
                    f"{volume:.2f}",
                    "-",
                ],
            ),
            (
                "ffplay",
                [
                    "-f",
                    "s16le",
                    "-ar",
                    str(rate),
                    "-ac",
                    "1",
                    "-nodisp",
                    "-autoexit",
                    "-loglevel",
                    "error",
                    "-volume",
                    str(round(volume * 100)),
                    "-",
                ],
            ),
        )
        for executable, arguments in candidates:
            if shutil.which(executable) is not None:
                return executable, arguments
        return None

    def elevenlabs_voices(self) -> list[dict[str, str]]:
        api_key = self.elevenlabs_key()
        if not api_key:
            raise RuntimeError(
                f"ElevenLabs API key missing; see {self.config.elevenlabs_api_key_file}"
            )
        request = urllib.request.Request(
            f"{self.config.elevenlabs_base_url}/voices",
            headers={
                "xi-api-key": api_key,
                "Accept": "application/json",
                "User-Agent": "pip-backend/0.1",
            },
        )
        timeout = max(5.0, float(self.config.elevenlabs_timeout_seconds))
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(self._http_error(error)) from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"could not reach ElevenLabs: {error.reason}") from error

        voices: list[dict[str, str]] = []
        for voice in data.get("voices", []):
            labels = voice.get("labels") or {}
            voices.append(
                {
                    "voice_id": str(voice.get("voice_id", "")),
                    "name": str(voice.get("name", "")),
                    "category": str(voice.get("category", "")),
                    "description": str(
                        labels.get("description")
                        or labels.get("use_case")
                        or labels.get("accent")
                        or ""
                    ),
                }
            )
        return voices

    # -- Piper ---------------------------------------------------------

    def _speak_piper(self, text: str) -> None:
        if not self._ensure_piper():
            raise RuntimeError("Piper is not ready")

        binary = self._piper_binary()
        if binary is None:
            raise RuntimeError("Piper binary is missing.")

        temporary = tempfile.NamedTemporaryFile(
            prefix="pip-speech-", suffix=".wav", delete=False
        )
        temporary.close()
        path = Path(temporary.name)

        try:
            result = subprocess.run(
                [
                    binary,
                    "-m",
                    str(self.model_path),
                    "-f",
                    str(path),
                    "--length-scale",
                    str(self.config.length_scale),
                    "--volume",
                    str(self.config.volume),
                    text,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip()[-500:] or "piper failed")
            self._play(path)
        finally:
            path.unlink(missing_ok=True)

    @staticmethod
    def _play(path: Path) -> None:
        players = (
            ("paplay", [str(path)]),
            ("pw-play", [str(path)]),
            ("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet", str(path)]),
        )
        for executable, arguments in players:
            if shutil.which(executable) is None:
                continue
            subprocess.run(
                [executable, *arguments],
                check=True,
                timeout=120,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        raise RuntimeError("No audio player found (paplay, pw-play, or ffplay).")

    @staticmethod
    def _speak_espeak(text: str) -> None:
        executable = shutil.which("espeak-ng") or shutil.which("espeak")
        if executable is None:
            raise RuntimeError("Neither Piper nor espeak-ng is available.")
        subprocess.run(
            [executable, "-v", "en+f3", "-s", "170", "-p", "60", text],
            check=True,
            timeout=60,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
