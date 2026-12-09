#!/usr/bin/env python3
"""Generate Pip's tiny chiptune chirps.

Pure standard library, no build step. Run from the repository root:

    python3 scripts/gen_sounds.py
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

RATE = 44_100
OUT_DIR = Path(__file__).resolve().parent.parent / "plasmoid" / "contents" / "sounds"

# name -> list of (frequency Hz, duration seconds)
MELODIES: dict[str, list[tuple[float, float]]] = {
    "pet": [(880, 0.07), (1174, 0.10)],
    "happy": [(784, 0.09), (988, 0.09), (1175, 0.17)],
    "excited": [(1047, 0.08), (1319, 0.08), (1568, 0.08), (2093, 0.20)],
    "wake": [(523, 0.08), (784, 0.08), (1047, 0.15)],
    "sleepy": [(659, 0.17), (523, 0.19), (392, 0.28)],
    "sleep": [(392, 0.24), (330, 0.30), (262, 0.42)],
    "error": [(220, 0.12), (185, 0.20)],
    "listen": [(880, 0.05), (1109, 0.05), (1319, 0.09)],
}

GAP = 0.025


def triangle(phase: float) -> float:
    return 2.0 * abs(2.0 * (phase - math.floor(phase + 0.5))) - 1.0


def sample(frequency: float, t: float) -> float:
    phase = frequency * t
    # A soft triangle with a touch of sine. Cute, not shrill.
    return 0.75 * triangle(phase) + 0.25 * math.sin(2.0 * math.pi * phase)


def render(notes: list[tuple[float, float]]) -> bytes:
    frames = bytearray()
    total = sum(duration for _, duration in notes) + GAP * len(notes)

    for index, (frequency, duration) in enumerate(notes):
        count = int(duration * RATE)
        attack = max(1, int(0.008 * RATE))
        release = max(1, int(0.035 * RATE))

        for i in range(count):
            t = i / RATE
            envelope = 1.0
            if i < attack:
                envelope = i / attack
            elif i > count - release:
                envelope = max(0.0, (count - i) / release)

            # Gentle vibrato makes it feel alive.
            vibrato = 1.0 + 0.004 * math.sin(2.0 * math.pi * 5.2 * t)
            value = sample(frequency * vibrato, t) * envelope * 0.24
            value = max(-1.0, min(1.0, value))
            frames += struct.pack("<h", int(value * 32767))

        frames += b"\x00\x00" * int(GAP * RATE)

    return bytes(frames)


def write_wav(name: str, data: bytes) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(data)
    print(f"wrote {path.relative_to(OUT_DIR.parent.parent.parent)}")


def main() -> None:
    for name, notes in MELODIES.items():
        write_wav(name, render(notes))


if __name__ == "__main__":
    main()
