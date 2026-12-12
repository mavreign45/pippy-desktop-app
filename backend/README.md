# Pip backend

Local ears, a Gemini brain, and a voice for the Pip Plasma widget.

```text
double-tap Pip once  →  parec (16 kHz mono)
                     →  auto-stop 0.8 s after you stop speaking
                     →  faster-whisper (local speech-to-text)
                     →  Google Gemini (short reply + emotion tag)
                     →  Kokoro (local), Piper (local), or ElevenLabs (cloud)
                     →  speakers
```

Microphone audio never leaves this machine. Only the transcribed text and the
short conversation history are sent to Gemini. The reply text stays local too
unless you switch the voice engine to ElevenLabs.

## Requirements

- `uv` (installs the Python environment and dependencies; it also fetches
  Python 3.13, because `kokoro-onnx` does not support 3.14 yet)
- PipeWire or PulseAudio (`parec`, `paplay`)
- `xdotool` for global cursor gaze on KDE Wayland (optional; hover gaze remains
  available without it)
- A Gemini API key from Google AI Studio
- ~350 MB free for the Whisper, Kokoro, and Piper models (downloaded once)

OpenCode is only needed if you switch `[brain].mode` back to `"opencode"`.

## Run it

```bash
./run.sh --check   # optional: verify models, voice, brain, and audio tools
./run.sh
```

The server binds `ws://127.0.0.1:8787/ws`. The plasmoid connects automatically
when voice is enabled.

Set the key before starting, either in the environment or in a file:

```bash
export GEMINI_API_KEY="your-key"

# or use the helper, which also restarts the service:
../scripts/set-gemini-key.sh
```

The key is read from `GEMINI_API_KEY`, then `GOOGLE_API_KEY`, then
`~/.config/pip/gemini.key`. `./run.sh --check` reports whether a key was found
without printing it.

The first start downloads:

- `base.en` Whisper model (~150 MB) into `models/whisper/`
- Kokoro model and voices (~140 MB) into `models/kokoro/` when the engine is
  `kokoro`
- `en_US-amy-medium` Piper voice (~60 MB) into `models/piper/` when the engine
  is `piper`, or when Kokoro needs the fallback and the voice is not present

## Configuration

Edit `config.toml`. The important knobs:

| Section | Key | Meaning |
| --- | --- | --- |
| `[audio]` | `input_device` | `parec` source name; empty uses the system default mic |
| `[audio]` | `highpass_hz` | Rumble filter cutoff before the VAD; 150 by default, 0 disables it |
| `[cursor]` | `enabled` | Send global cursor coordinates to Pip's eyes |
| `[cursor]` | `interval_ms` | Cursor polling interval; 50 is smooth without being noisy |
| `[stt]` | `model` | `base.en` (fast) or `small.en` / `distil-small.en` (more accurate, slower) |
| `[stt]` | `min_rms` | Absolute speech floor under the Silero VAD. Raise it only if Pip reacts to room noise |
| `[brain]` | `mode` | `gemini`, `opencode`, or `echo` |
| `[brain.gemini]` | `model` | Gemini model; defaults to `gemini-3.5-flash-lite` |
| `[brain.gemini]` | `fallback_models` | Models tried in order if the primary is busy |
| `[brain.gemini]` | `thinking_level` | `low` for snappy voice replies, or `medium` / `high` |
| `[brain.gemini]` | `history_turns` | How many exchanges Pip remembers |
| `[brain.opencode]` | `agent` / `model` | The OpenCode agent and model if you use that mode |
| `[tools]` | `enabled` | Allow the local desktop actions below |
| `[tools]` | `screenshot_dir` | Where screenshots are saved |
| `[tts]` | `voice` | Piper voice name; used as the fallback and downloaded on demand |
| `[tts]` | `enabled` | Set `false` for text-only replies |
| `[tts]` | `engine` | `kokoro` (local, most natural), `piper` (local, faster), `elevenlabs` (cloud), or `espeak` (robotic) |
| `[tts.kokoro]` | `voice` | `af_heart`, `af_bella`, `af_nicole`, `af_sarah`, `af_sky`, `bf_emma`, … |
| `[tts.kokoro]` | `lang` | `en-us` or `en-gb`; keep it matched to the voice |
| `[tts.kokoro]` | `speed` | 0.5–2.0; 1.0 is neutral, slightly lower is softer |
| `[tts.kokoro]` | `model_url` / `voices_url` | Advanced: use the fp16 model or a different Kokoro release |
| `[tts.elevenlabs]` | `voice_id` | Voice ID copied from ElevenLabs; empty falls back to Piper |
| `[tts.elevenlabs]` | `model` | `eleven_flash_v2_5` (fast, cheap) or a v3/v4 model for more expression |
| `[tts.elevenlabs]` | `output_format` | `pcm_24000` streams straight to the speakers; `pcm_44100` needs a Pro plan |
| `[tts.elevenlabs]` | `stability` / `style` | Lower stability and a little style keep Pip playful |
| `[tts.elevenlabs]` | `speed` | 0.7–1.2; supported by Flash v2.5 and Multilingual v2 |

Environment overrides: `PIP_PORT`, `PIP_AUDIO_DEVICE`, `PIP_CURSOR`,
`PIP_STT_MODEL`, `PIP_STT_DEVICE`, `PIP_BRAIN_MODE`, `PIP_GEMINI_MODEL`,
`PIP_GEMINI_FALLBACK_MODELS`, `PIP_GEMINI_API_KEY`, `PIP_GEMINI_KEY_FILE`,
`PIP_GEMINI_THINKING`,
`PIP_BRAIN_MODEL`, `PIP_OPENCODE_BIN`, `PIP_TOOLS`, `PIP_SCREENSHOT_DIR`,
`PIP_TTS`, `PIP_TTS_VOICE`, `PIP_TTS_ENGINE`, `PIP_PIPER_BIN`,
`PIP_KOKORO_VOICE`, `PIP_KOKORO_LANG`, `PIP_KOKORO_SPEED`, `PIP_KOKORO_DIR`,
`PIP_KOKORO_MODEL_URL`, `PIP_KOKORO_VOICES_URL`,
`PIP_ELEVENLABS_API_KEY`, `PIP_ELEVENLABS_KEY_FILE`, `PIP_ELEVENLABS_VOICE_ID`,
`PIP_ELEVENLABS_MODEL`, `PIP_ELEVENLABS_FORMAT`, `PIP_ELEVENLABS_BASE_URL`.

## A nicer local voice with Kokoro

Kokoro-82M is a small open model (Apache-2.0) with remarkably natural female
voices. It runs on the CPU, needs no account, and is the default engine:

```toml
[tts]
engine = "kokoro"

[tts.kokoro]
voice = "af_heart"   # af_bella, af_nicole, af_sarah, af_sky, bf_emma, …
lang = "en-us"
speed = 1.0
```

The first `./run.sh --check` or start downloads the INT8 model and voices
(~140 MB) into `models/kokoro/`. Switching voices is instant after that; all the
voices come in the same file. `./run.sh --voices` lists them and marks the
current one. If Kokoro is unavailable, Pip falls back to Piper and then
espeak-ng instead of going silent.

Kokoro is slower than Piper on a low-power CPU, but it sounds much less
synthetic. If you want the fastest local reply, use `engine = "piper"` with
`en_US-hfc_female-medium` or `en_GB-jenny_dioco-medium`.

## A nicer voice with ElevenLabs

Kokoro is local, private, and free, but ElevenLabs still sounds more alive and
its streaming endpoint starts in a couple hundred milliseconds.

1. Save the key (it is stored with `chmod 600` under `~/.config/pip/`):

   ```bash
   ../scripts/set-elevenlabs-key.sh
   ```

   or export `ELEVENLABS_API_KEY`.

2. Switch engines in `config.toml` (leave `voice_id` empty for now):

   ```toml
   [tts]
   engine = "elevenlabs"
   ```

3. Pick a voice. With the engine set, `--voices` lists the IDs on your account;
   the voice you like in the ElevenLabs UI is the one to copy:

   ```bash
   ./run.sh --voices
   ```

   Copy the chosen ID into `[tts.elevenlabs].voice_id`.

4. Restart and run `./run.sh --check`; it prints the engine, key state, and
   voice ID without printing the key.

Notes:

- The reply text leaves the machine when ElevenLabs is the engine. With Kokoro
  or Piper, audio and text both stay local. Only switch if that is acceptable.
- ElevenLabs bills per character. Pip's replies are short, so a conversation of,
  say, 200 characters costs well under a cent at $0.04–0.08 per 1,000
  characters. The free tier includes 10,000 characters, and Voice Library
  voices cannot be used through the API on the free plan.
- If the key is missing, the voice ID is empty, the request fails, or the
  account is out of credits, Pip logs the reason and speaks with Piper instead
  of going silent.
- `stability` around 0.4 plus `style` around 0.2–0.4 gives a lively delivery;
  raise `stability` if the voice starts drifting between replies.

## The brain

Gemini receives a small system prompt that describes Pip's personality and a
strict JSON response schema:

```json
{"reply":"something short and warm","emotion":"happy"}
```

The backend keeps the last `history_turns` exchanges in `state/gemini.json`, so
Pip remembers the conversation across restarts. Delete that file for a fresh
start. The request uses `thinkingLevel: "low"` by default because Pip needs to
answer quickly, not solve a theorem. If the primary model is busy or missing,
Pip automatically tries `fallback_models` in order and keeps using the one that
answered until the backend restarts.

`mode = "echo"` repeats your transcript without network access, which is handy
for testing the microphone and voice. `mode = "opencode"` keeps the old local
agent path described in `../.opencode/agents/pip.md`.

If the key or model is missing, `./run.sh --check` prints the failure and the
widget shows a speech bubble instead of crashing.

## Desktop tools

When the brain is Gemini, Pip can act on the desktop through a fixed local
allowlist:

| Tool | Action |
| --- | --- |
| `open_website` | Open an `http` or `https` URL in the default browser |
| `set_volume` | Set the default output volume, clamped to 0–100 |
| `media_control` | Play, pause, next, previous, or stop via `playerctl` or MPRIS |
| `take_screenshot` | Save a PNG under `[tools].screenshot_dir` |
| `set_timer` | Schedule a desktop notification via a transient systemd user unit |
| `get_current_time` | Return the local date and time |

Gemini receives the declarations and may return one or more `functionCall`
parts. The backend runs each call, returns a matching `functionResponse` keyed
by the call id, and lets the model phrase the final reply. Gemini 3 thought
signatures are preserved exactly — including parallel calls, where only the
first part carries one — because the API rejects the next request without them.
Tool rounds are not stored in the conversation history; only your transcript and
Pip's final answer are.

Every action uses an argument list rather than a shell, validates its inputs
(only `http`/`https`, volume clamped, fixed timer limits), and checks that the
underlying program exists before offering the tool. `./run.sh --check` prints
the tools available on this machine. Disable them with `[tools].enabled = false`.
Screenshots stay local and are never uploaded.

## Protocol

The plasmoid and backend exchange JSON over the WebSocket.

Plasmoid → backend:

```json
{"type":"hello","client":"plasmoid"}
{"type":"talk","action":"start"}
{"type":"talk","action":"start","followUp":true}
{"type":"talk","action":"stop"}
```

`start` begins listening. The backend scores the microphone with Silero VAD and
sends the utterance to the brain on its own after 0.8 s without speech, so `stop`
is only needed for an early manual send. The 30 s limit is a safety net.
`followUp` is the quiet continuation after a reply: no listening chirp, and if
nothing is said within 6 s it returns to idle without an error.

Backend → plasmoid:

```json
{"type":"hello","backend":"pip","version":"0.1.0"}
{"type":"state","value":"listening"}
{"type":"transcript","text":"what you said"}
{"type":"reply","text":"Pip's answer","emotion":"happy"}
{"type":"state","value":"thinking"}
{"type":"state","value":"speaking"}
{"type":"state","value":"idle"}
{"type":"error","message":"friendly failure"}
```

## Privacy and safety

- The WebSocket listens on loopback only.
- Recording starts only on a `talk start` (including conversation follow-ups),
  and stops on silence, `talk stop`, or disconnect.
- Raw audio is held in memory for the duration of one utterance and never
  written to disk.
- The transcript and the recent conversation history are sent to Gemini; audio
  is not.
- With `engine = "kokoro"` or `"piper"`, the reply text also stays local. With
  `engine = "elevenlabs"`, only the reply text is sent to ElevenLabs to be
  synthesized; recordings and transcripts are not.
- Desktop tools run locally. Gemini sees the tool name, arguments, and result so
  it can confirm the action; screenshots and their contents stay on this machine.
- Kokoro and Piper synthesis write a temporary WAV only long enough to play it;
  the ElevenLabs stream is played as it arrives and never written to disk.

## Troubleshooting

**“my brain is offline” in the widget** — the backend is not running, or the
WebSocket URL in Pip's settings does not match `config.toml`.

**“I need a Gemini API key”** — `GEMINI_API_KEY` is not set and
`~/.config/pip/gemini.key` is missing or empty. After adding the key, restart the
backend (`systemctl --user restart pip-backend.service`).

**“My Gemini API key was rejected”** — the key is wrong, expired, or lacks access
to the configured model. Check it in Google AI Studio and run `./run.sh --check`.

**Pip hears nothing** — check `parec` captures from the right source:
`parec --format=s16le --rate=16000 --channels=1 | wc -c` should grow. Use
`pavucontrol` to set the default input.

**Pip hears noise or mishears you** — check the capture gain before changing the
model. Digital microphone arrays often reach 0 dB well below 100%:
`pactl get-source-volume @DEFAULT_SOURCE@`. Try about 60% with
`pactl set-source-volume @DEFAULT_SOURCE@ 60%`. The recorder also applies the
`[audio].highpass_hz` filter (150 Hz by default) before the VAD and Whisper; raise
it slightly if your room has heavy low-frequency rumble. Check the `vad peak` in
the `talk ended` log line to see whether speech is being detected.

**A desktop tool does nothing** — run `./run.sh --check` to see which tools are
available. Media control needs `playerctl` or `gdbus` with an MPRIS player;
screenshots need `spectacle`; timers need `notify-send`. Missing tools are
simply not offered to the model.

**No voice** — run `./run.sh --check`. If Piper is missing, the backend falls
back to `espeak-ng`. You can also set `PIP_TTS=0` to silence it.

**ElevenLabs fails or sounds robotic** — the log line says why. `401` means a
bad or revoked key; `402`/`quota_exceeded` means the account is out of credits;
a missing `voice_id` is reported at startup, and `./run.sh --voices` lists the
IDs on your account. Until it works, Pip keeps answering with Piper, so the
failure is quiet in conversation. Also check that the chosen voice is usable
through the API: Voice Library voices are not available on the free plan.

**Wrong or slow transcripts** — switch `[stt].model` to `small.en` for accuracy,
or `distil-small.en` for a middle ground.
