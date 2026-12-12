from __future__ import annotations

import logging

import numpy as np

log = logging.getLogger("pip.vad")

SAMPLE_RATE = 16000
FRAME_SAMPLES = 512  # 32 ms at 16 kHz, what Silero v6 expects
CONTEXT_SAMPLES = 64
FRAME_BYTES = FRAME_SAMPLES * 2


class StreamingVad:
    """Frame-by-frame Silero VAD with its own recurrent state.

    The model bundled with faster-whisper is used, so Pip gains noise-robust
    endpointing without a new dependency or another model download. Each call
    to :meth:`feed` consumes whole 512-sample frames and returns the highest
    speech probability found in them, or ``None`` when no complete frame has
    arrived yet.
    """

    def __init__(self) -> None:
        from faster_whisper.vad import get_vad_model

        self._session = get_vad_model().session
        self._pending = bytearray()
        self._h: np.ndarray
        self._c: np.ndarray
        self._context: np.ndarray
        self.reset()

    def reset(self) -> None:
        self._pending.clear()
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, CONTEXT_SAMPLES), dtype=np.float32)

    def feed(self, pcm: bytes) -> float | None:
        if pcm:
            self._pending.extend(pcm)

        best: float | None = None
        while len(self._pending) >= FRAME_BYTES:
            raw = bytes(self._pending[:FRAME_BYTES])
            del self._pending[:FRAME_BYTES]
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            block = samples.reshape(1, -1)
            model_input = np.concatenate([self._context, block], axis=1)
            output, self._h, self._c = self._session.run(
                None,
                {"input": model_input, "h": self._h, "c": self._c},
            )
            self._context = block[:, -CONTEXT_SAMPLES:]
            probability = float(np.ravel(output)[0])
            best = probability if best is None else max(best, probability)

        return best
