from __future__ import annotations

import logging
import threading

import numpy as np

from .config import SttConfig

log = logging.getLogger("pip.stt")


class Transcriber:
    """Local speech-to-text. The model is loaded lazily and reused."""

    def __init__(self, config: SttConfig) -> None:
        self.config = config
        self._model = None
        self._lock = threading.Lock()

    @property
    def model_path(self):
        return self.config.download_root

    def load(self) -> None:
        if self._model is not None:
            return

        with self._lock:
            if self._model is not None:
                return

            from faster_whisper import WhisperModel

            self.config.download_root.mkdir(parents=True, exist_ok=True)
            log.info(
                "loading whisper %s on %s (%s)",
                self.config.model,
                self.config.device,
                self.config.compute_type,
            )
            self._model = WhisperModel(
                self.config.model,
                device=self.config.device,
                compute_type=self.config.compute_type,
                download_root=str(self.config.download_root),
            )
            log.info("whisper ready")

    def transcribe(self, pcm: bytes) -> str:
        if not pcm:
            return ""

        self.load()
        audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        if audio.size == 0:
            return ""

        segments, info = self._model.transcribe(
            audio,
            beam_size=self.config.beam_size,
            language=None if self.config.language == "auto" else self.config.language,
            vad_filter=self.config.vad_filter,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        log.info("transcribed %.2fs as %r", audio.size / 16000, text)
        return text
