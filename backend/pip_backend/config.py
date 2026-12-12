from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
CONFIG_HOME = Path(os.getenv("XDG_CONFIG_HOME", "~/.config")).expanduser()
DEFAULT_GEMINI_KEY_FILE = CONFIG_HOME / "pip" / "gemini.key"
DEFAULT_ELEVENLABS_KEY_FILE = CONFIG_HOME / "pip" / "elevenlabs.key"
DEFAULT_KOKORO_BASE_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
)
DEFAULT_KOKORO_MODEL_URL = f"{DEFAULT_KOKORO_BASE_URL}/kokoro-v1.0.int8.onnx"
DEFAULT_KOKORO_VOICES_URL = f"{DEFAULT_KOKORO_BASE_URL}/voices-v1.0.bin"


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8787


@dataclass
class AudioConfig:
    input_device: str = ""
    highpass_hz: float = 150.0


@dataclass
class CursorConfig:
    enabled: bool = True
    interval_ms: int = 50


@dataclass
class SttConfig:
    model: str = "base.en"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str = "en"
    beam_size: int = 1
    vad_filter: bool = True
    download_root: Path = BACKEND_DIR / "models" / "whisper"
    min_rms: int = 30


@dataclass
class BrainConfig:
    mode: str = "gemini"
    provider: str = "opencode"
    agent: str = "pip"
    model: str = "opencode-go/glm-5.3-flash"
    workdir: Path = BACKEND_DIR.parent
    timeout_seconds: float = 75.0
    state_file: Path = BACKEND_DIR / "state" / "session.json"
    binary: str = "opencode"


@dataclass
class GeminiConfig:
    model: str = "gemini-3.5-flash-lite"
    fallback_models: tuple[str, ...] = ("gemini-2.5-flash", "gemini-3.5-flash")
    base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    api_key: str = ""
    api_key_env: str = "GEMINI_API_KEY"
    api_key_file: Path = DEFAULT_GEMINI_KEY_FILE
    thinking_level: str = "low"
    max_output_tokens: int = 1024
    timeout_seconds: float = 30.0
    history_turns: int = 12
    state_file: Path = BACKEND_DIR / "state" / "gemini.json"


@dataclass
class TtsConfig:
    enabled: bool = True
    engine: str = "piper"
    voice: str = "en_US-amy-medium"
    voice_dir: Path = BACKEND_DIR / "models" / "piper"
    length_scale: float = 1.0
    volume: float = 0.9
    piper_binary: str = ""
    kokoro_voice: str = "af_heart"
    kokoro_lang: str = "en-us"
    kokoro_speed: float = 1.0
    kokoro_model_dir: Path = BACKEND_DIR / "models" / "kokoro"
    kokoro_model_url: str = DEFAULT_KOKORO_MODEL_URL
    kokoro_voices_url: str = DEFAULT_KOKORO_VOICES_URL
    kokoro_timeout_seconds: float = 600.0
    elevenlabs_api_key: str = ""
    elevenlabs_api_key_file: Path = DEFAULT_ELEVENLABS_KEY_FILE
    elevenlabs_base_url: str = "https://api.elevenlabs.io/v1"
    elevenlabs_voice_id: str = ""
    elevenlabs_model: str = "eleven_flash_v2_5"
    elevenlabs_output_format: str = "pcm_24000"
    elevenlabs_stability: float = 0.4
    elevenlabs_similarity_boost: float = 0.75
    elevenlabs_style: float = 0.25
    elevenlabs_speed: float = 1.0
    elevenlabs_speaker_boost: bool = False
    elevenlabs_timeout_seconds: float = 30.0


@dataclass
class ToolsConfig:
    enabled: bool = True
    screenshot_dir: Path = Path("~/Pictures/Screenshots")


@dataclass
class Config:
    server: ServerConfig
    audio: AudioConfig
    cursor: CursorConfig
    stt: SttConfig
    brain: BrainConfig
    gemini: GeminiConfig
    tts: TtsConfig
    tools: ToolsConfig
    base_dir: Path = BACKEND_DIR


def _path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()
    return path


def _env_str(name: str, fallback: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else fallback


def _env_bool(name: str, fallback: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return fallback
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def _string_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        items: list[object] = value.split(",")
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return ()
    return tuple(str(item).strip() for item in items if str(item).strip())


def load_config(path: str | Path | None = None) -> Config:
    config_path = Path(path) if path else BACKEND_DIR / "config.toml"
    raw: dict = {}
    if config_path.exists():
        with config_path.open("rb") as handle:
            raw = tomllib.load(handle)

    server_raw = raw.get("server", {})
    audio_raw = raw.get("audio", {})
    cursor_raw = raw.get("cursor", {})
    stt_raw = raw.get("stt", {})
    brain_raw = raw.get("brain", {})
    gemini_raw = brain_raw.get("gemini", {})
    opencode_raw = brain_raw.get("opencode", {})
    tts_raw = raw.get("tts", {})
    kokoro_raw = tts_raw.get("kokoro", {})
    elevenlabs_raw = tts_raw.get("elevenlabs", {})
    tools_raw = raw.get("tools", {})

    server = ServerConfig(
        host=_env_str("PIP_HOST", server_raw.get("host", "127.0.0.1")),
        port=int(_env_str("PIP_PORT", str(server_raw.get("port", 8787)))),
    )

    audio = AudioConfig(
        input_device=_env_str("PIP_AUDIO_DEVICE", audio_raw.get("input_device", "")),
        highpass_hz=max(0.0, float(audio_raw.get("highpass_hz", 150))),
    )

    cursor = CursorConfig(
        enabled=_env_bool("PIP_CURSOR", bool(cursor_raw.get("enabled", True))),
        interval_ms=max(25, int(cursor_raw.get("interval_ms", 50))),
    )

    stt = SttConfig(
        model=_env_str("PIP_STT_MODEL", stt_raw.get("model", "base.en")),
        device=_env_str("PIP_STT_DEVICE", stt_raw.get("device", "cpu")),
        compute_type=_env_str("PIP_STT_COMPUTE_TYPE", stt_raw.get("compute_type", "int8")),
        language=_env_str("PIP_STT_LANGUAGE", stt_raw.get("language", "en")),
        beam_size=int(stt_raw.get("beam_size", 1)),
        vad_filter=bool(stt_raw.get("vad_filter", True)),
        download_root=_path(stt_raw.get("download_root", "models/whisper")),
        min_rms=int(stt_raw.get("min_rms", 30)),
    )

    brain = BrainConfig(
        mode=_env_str("PIP_BRAIN_MODE", brain_raw.get("mode", "gemini")),
        provider=_env_str("PIP_BRAIN_PROVIDER", brain_raw.get("provider", "opencode")),
        agent=_env_str(
            "PIP_BRAIN_AGENT", opencode_raw.get("agent", brain_raw.get("agent", "pip"))
        ),
        model=_env_str(
            "PIP_BRAIN_MODEL",
            opencode_raw.get(
                "model", brain_raw.get("model", "opencode-go/glm-5.3-flash")
            ),
        ),
        workdir=_path(opencode_raw.get("workdir", brain_raw.get("workdir", ".."))),
        timeout_seconds=float(
            opencode_raw.get("timeout_seconds", brain_raw.get("timeout_seconds", 75))
        ),
        state_file=_path(
            opencode_raw.get(
                "state_file", brain_raw.get("state_file", "state/session.json")
            )
        ),
        binary=_env_str(
            "PIP_OPENCODE_BIN", opencode_raw.get("binary", brain_raw.get("binary", "opencode"))
        ),
    )

    gemini = GeminiConfig(
        model=_env_str(
            "PIP_GEMINI_MODEL", gemini_raw.get("model", "gemini-3.5-flash-lite")
        ),
        fallback_models=_string_tuple(
            os.getenv("PIP_GEMINI_FALLBACK_MODELS")
            or gemini_raw.get(
                "fallback_models",
                ["gemini-2.5-flash", "gemini-3.5-flash"],
            )
        ),
        base_url=_env_str(
            "PIP_GEMINI_BASE_URL",
            gemini_raw.get(
                "base_url", "https://generativelanguage.googleapis.com/v1beta"
            ),
        ),
        api_key=_env_str("PIP_GEMINI_API_KEY", gemini_raw.get("api_key", "")),
        api_key_env=_env_str(
            "PIP_GEMINI_API_KEY_ENV", gemini_raw.get("api_key_env", "GEMINI_API_KEY")
        ),
        api_key_file=_path(
            _env_str(
                "PIP_GEMINI_KEY_FILE",
                gemini_raw.get("api_key_file", str(DEFAULT_GEMINI_KEY_FILE)),
            )
        ),
        thinking_level=_env_str(
            "PIP_GEMINI_THINKING", gemini_raw.get("thinking_level", "low")
        ),
        max_output_tokens=max(64, int(gemini_raw.get("max_output_tokens", 1024))),
        timeout_seconds=float(gemini_raw.get("timeout_seconds", 30)),
        history_turns=max(0, int(gemini_raw.get("history_turns", 12))),
        state_file=_path(
            gemini_raw.get("state_file", "state/gemini.json")
        ),
    )

    tts = TtsConfig(
        enabled=_env_bool("PIP_TTS", bool(tts_raw.get("enabled", True))),
        engine=_env_str("PIP_TTS_ENGINE", tts_raw.get("engine", "piper")),
        voice=_env_str("PIP_TTS_VOICE", tts_raw.get("voice", "en_US-amy-medium")),
        voice_dir=_path(tts_raw.get("voice_dir", "models/piper")),
        length_scale=float(tts_raw.get("length_scale", 1.0)),
        volume=_clamp(float(tts_raw.get("volume", 0.9)), 0.0, 1.0),
        piper_binary=_env_str("PIP_PIPER_BIN", tts_raw.get("piper_binary", "")),
        kokoro_voice=_env_str(
            "PIP_KOKORO_VOICE", kokoro_raw.get("voice", "af_heart")
        ),
        kokoro_lang=_env_str("PIP_KOKORO_LANG", kokoro_raw.get("lang", "en-us")),
        kokoro_speed=_clamp(
            float(_env_str("PIP_KOKORO_SPEED", str(kokoro_raw.get("speed", 1.0)))),
            0.5,
            2.0,
        ),
        kokoro_model_dir=_path(
            _env_str("PIP_KOKORO_DIR", kokoro_raw.get("model_dir", "models/kokoro"))
        ),
        kokoro_model_url=_env_str(
            "PIP_KOKORO_MODEL_URL",
            kokoro_raw.get("model_url", DEFAULT_KOKORO_MODEL_URL),
        ),
        kokoro_voices_url=_env_str(
            "PIP_KOKORO_VOICES_URL",
            kokoro_raw.get("voices_url", DEFAULT_KOKORO_VOICES_URL),
        ),
        kokoro_timeout_seconds=max(
            30.0, float(kokoro_raw.get("timeout_seconds", 600))
        ),
        elevenlabs_api_key=_env_str(
            "PIP_ELEVENLABS_API_KEY", elevenlabs_raw.get("api_key", "")
        ),
        elevenlabs_api_key_file=_path(
            _env_str(
                "PIP_ELEVENLABS_KEY_FILE",
                elevenlabs_raw.get(
                    "api_key_file", str(DEFAULT_ELEVENLABS_KEY_FILE)
                ),
            )
        ),
        elevenlabs_base_url=_env_str(
            "PIP_ELEVENLABS_BASE_URL",
            elevenlabs_raw.get("base_url", "https://api.elevenlabs.io/v1"),
        ).rstrip("/"),
        elevenlabs_voice_id=_env_str(
            "PIP_ELEVENLABS_VOICE_ID", elevenlabs_raw.get("voice_id", "")
        ),
        elevenlabs_model=_env_str(
            "PIP_ELEVENLABS_MODEL",
            elevenlabs_raw.get("model", "eleven_flash_v2_5"),
        ),
        elevenlabs_output_format=_env_str(
            "PIP_ELEVENLABS_FORMAT",
            elevenlabs_raw.get("output_format", "pcm_24000"),
        ),
        elevenlabs_stability=_clamp(
            float(elevenlabs_raw.get("stability", 0.4)), 0.0, 1.0
        ),
        elevenlabs_similarity_boost=_clamp(
            float(elevenlabs_raw.get("similarity_boost", 0.75)), 0.0, 1.0
        ),
        elevenlabs_style=_clamp(float(elevenlabs_raw.get("style", 0.25)), 0.0, 1.0),
        elevenlabs_speed=_clamp(float(elevenlabs_raw.get("speed", 1.0)), 0.7, 1.2),
        elevenlabs_speaker_boost=_env_bool(
            "PIP_ELEVENLABS_SPEAKER_BOOST",
            bool(elevenlabs_raw.get("speaker_boost", False)),
        ),
        elevenlabs_timeout_seconds=max(
            5.0, float(elevenlabs_raw.get("timeout_seconds", 30))
        ),
    )

    tools = ToolsConfig(
        enabled=_env_bool("PIP_TOOLS", bool(tools_raw.get("enabled", True))),
        screenshot_dir=_path(
            _env_str(
                "PIP_SCREENSHOT_DIR",
                tools_raw.get("screenshot_dir", "~/Pictures/Screenshots"),
            )
        ),
    )

    return Config(
        server=server,
        audio=audio,
        cursor=cursor,
        stt=stt,
        brain=brain,
        gemini=gemini,
        tts=tts,
        tools=tools,
    )
