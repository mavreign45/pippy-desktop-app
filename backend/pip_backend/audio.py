from __future__ import annotations

import asyncio
import logging
import math
import shutil

import numpy as np

log = logging.getLogger("pip.audio")

BYTES_PER_SECOND = 16000 * 2  # mono, 16-bit


class HighPass:
    """Cascaded RBJ high-pass biquads for removing microphone rumble.

    Laptop microphones pick up a lot of energy below the voice band: fans,
    desk thumps and mains hum. Filtering before the VAD and Whisper keeps the
    noise floor down without touching the consonants that matter.
    """

    def __init__(self, cutoff_hz: float, rate: int = 16000, sections: int = 2) -> None:
        self._sections: list[tuple[float, float, float, float, float]] = []
        self._states: list[list[float]] = []
        if cutoff_hz <= 0:
            return

        cutoff = min(cutoff_hz, rate / 2 - 1)
        w0 = 2 * math.pi * cutoff / rate
        cos_w0 = math.cos(w0)
        alpha = math.sin(w0) / (2 * math.sqrt(0.5))  # Butterworth Q
        b0 = (1 + cos_w0) / 2
        b1 = -(1 + cos_w0)
        b2 = (1 + cos_w0) / 2
        a0 = 1 + alpha
        a1 = -2 * cos_w0
        a2 = 1 - alpha

        coefficients = (b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0)
        self._sections = [coefficients] * max(1, sections)
        self._states = [[0.0, 0.0] for _ in self._sections]

    @property
    def enabled(self) -> bool:
        return bool(self._sections)

    def reset(self) -> None:
        for state in self._states:
            state[:] = [0.0, 0.0]

    def process(self, pcm: bytes) -> bytes:
        if not self._sections or not pcm:
            return pcm
        if len(pcm) % 2:
            # 16-bit PCM is always even; never let a truncated tail poison the
            # stream alignment for the rest of the utterance.
            pcm = pcm[:-1]

        samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
        for index, (b0, b1, b2, a1, a2) in enumerate(self._sections):
            z1, z2 = self._states[index]
            for position in range(samples.size):
                value = float(samples[position])
                output = b0 * value + z1
                z1 = b1 * value - a1 * output + z2
                z2 = b2 * value - a2 * output
                samples[position] = output
            self._states[index] = [z1, z2]

        return np.clip(samples, -32768, 32767).astype(np.int16).tobytes()


def rms_level(pcm: bytes) -> float:
    """Root-mean-square amplitude of 16-bit mono PCM."""
    if not pcm:
        return 0.0
    samples = np.frombuffer(pcm, dtype=np.int16)
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))


class Recorder:
    """Push-to-talk microphone capture backed by parec."""

    def __init__(self, device: str = "", highpass_hz: float = 150.0) -> None:
        self.device = device
        self._filter = HighPass(highpass_hz)
        self._process: asyncio.subprocess.Process | None = None
        self._reader: asyncio.Task | None = None
        self._chunks: list[bytes] = []
        self._fresh = bytearray()
        self._lock = asyncio.Lock()

    @property
    def active(self) -> bool:
        return self._process is not None and self._process.returncode is None

    async def start(self) -> None:
        async with self._lock:
            if self.active:
                return

            if shutil.which("parec") is None:
                raise RuntimeError("parec is missing. Install pulseaudio-utils or pipewire-pulse.")

            self._chunks = []
            self._fresh.clear()
            self._filter.reset()
            command = [
                "parec",
                "--format=s16le",
                "--rate=16000",
                "--channels=1",
                "--latency-msec=20",
            ]
            if self.device:
                command.append(f"--device={self.device}")

            self._process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            self._reader = asyncio.create_task(self._read())
            log.info("recording")

    def recent_rms(self, seconds: float) -> float:
        """Level of the last `seconds` of audio captured so far."""
        want = int(seconds * BYTES_PER_SECOND)
        tail = bytearray()
        for chunk in reversed(self._chunks):
            tail[:0] = chunk
            if len(tail) >= want:
                break
        return rms_level(bytes(tail[-want:])) if tail else 0.0

    def take_new_audio(self) -> bytes:
        """Return audio captured since the last call, and clear the buffer."""
        data = bytes(self._fresh)
        self._fresh.clear()
        return data

    async def _read(self) -> None:
        assert self._process is not None
        assert self._process.stdout is not None
        try:
            while True:
                chunk = await self._process.stdout.read(2048)
                if not chunk:
                    break
                filtered = self._filter.process(chunk)
                self._chunks.append(filtered)
                self._fresh.extend(filtered)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("microphone read failed")

    async def stop(self) -> bytes:
        async with self._lock:
            process = self._process
            reader = self._reader
            self._process = None
            self._reader = None

            if process is None:
                return b""

            if process.returncode is None:
                process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()

            if reader is not None:
                try:
                    await asyncio.wait_for(reader, timeout=2.0)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    reader.cancel()

            data = b"".join(self._chunks)
            self._chunks = []
            log.info("recorded %.2fs", len(data) / BYTES_PER_SECOND)
            return data
