from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from .config import load_config
from .server import PipServer
from .tts import Speaker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pip-backend",
        description="Voice and brain backend for the Pip Plasma widget.",
    )
    parser.add_argument("--config", type=Path, help="Path to config.toml")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check dependencies, load models, and exit.",
    )
    parser.add_argument(
        "--voices",
        action="store_true",
        help="List the voices for the configured TTS engine and exit.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    config = load_config(args.config)

    if args.voices:
        speaker = Speaker(config.tts)
        if speaker.engine == "kokoro":
            try:
                kokoro_voices = speaker.kokoro_voices()
            except Exception as error:
                print(f"Could not list Kokoro voices: {error}", file=sys.stderr)
                return 1
            for name in kokoro_voices:
                marker = " (current)" if name == config.tts.kokoro_voice else ""
                print(f"{name}{marker}")
            return 0

        try:
            voices = speaker.elevenlabs_voices()
        except Exception as error:
            print(f"Could not list ElevenLabs voices: {error}", file=sys.stderr)
            return 1
        if not voices:
            print("No voices found on this account.")
            return 0
        for voice in sorted(voices, key=lambda item: item["name"].lower()):
            notes = " / ".join(
                part for part in (voice["category"], voice["description"]) if part
            )
            print(f"{voice['voice_id']}  {voice['name']:<24} {notes}".rstrip())
        return 0

    server = PipServer(config)

    if args.check:
        asyncio.run(server.check())
        return 0

    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        print()
    return 0
