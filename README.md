<div align="center">

<img src="docs/screenshot-desktop.png" alt="Pip, a glossy clay ball with a brown hat, sitting on a KDE Plasma desktop" width="880">

# Pip

**A tiny, expressive desktop companion for KDE Plasma 6.**
Pet it, talk to it, and it answers in a natural local voice.

[![License: MIT](https://img.shields.io/badge/license-MIT-2b2b2b.svg)](LICENSE)
[![KDE Plasma 6](https://img.shields.io/badge/KDE%20Plasma-6-1d99f3.svg)](https://kde.org/plasma-desktop/)
[![QML](https://img.shields.io/badge/widget-QML-41cd52.svg)](https://doc.qt.io/qt-6/qmlapplications.html)
[![Python 3.13](https://img.shields.io/badge/backend-Python%203.13-3776ab.svg)](backend/pyproject.toml)
[![No telemetry](https://img.shields.io/badge/telemetry-none-2b2b2b.svg)](#privacy-and-security)

</div>

---

## Overview

Pip is a round clay-ball robot that lives on your desktop. Its eyes and mouth
are projected onto a real sphere, so the face bends around the rim and slides
out of sight when the ball turns away. A shaded cowboy hat turns, rolls, and
squashes with it. It blinks, follows your pointer, gets happier when you pet it,
grows sleepy when you ignore it, and plays a set of expressive moves.

The project has two halves:

- **`plasmoid/`** — the Plasma 6 desktop widget. Pure QML, no images, no C++,
  and no build step.
- **`backend/`** — an optional Python voice backend: local speech-to-text, a
  Gemini brain, and natural local text-to-speech through Kokoro, with Piper and
  espeak-ng as fallbacks. ElevenLabs is supported as an optional cloud voice.

The widget works completely on its own. Start the backend when you want Pip to
listen, talk, follow the cursor anywhere on screen, and use desktop tools.

<div align="center">
<img src="docs/screenshot-hero.png" alt="Pip up close, smiling under its hat" width="260">
</div>

## Contents

- [Features](#features)
- [Compatibility](#compatibility)
- [Gallery](#gallery)
- [Install](#install)
- [Usage](#usage)
- [Settings](#settings)
- [The moves](#the-moves)
- [Voice pipeline](#voice-pipeline)
- [Voice engines](#voice-engines)
- [Configuration](#configuration)
- [Desktop tools](#desktop-tools)
- [Privacy and security](#privacy-and-security)
- [Project layout](#project-layout)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)
- [License](#license)

## Features

### Companion

| | |
| --- | --- |
| **A real 3D ball** | Every facial feature is projected onto a sphere with clay shading and soft rim lighting. Turn the far side toward you and the eyes genuinely disappear behind the curve. |
| **Cursor aware** | Hovering over Pip turns the whole ball toward your pointer, with smoothed gaze, body tilt, and blinks. With the backend running, Pip follows the pointer anywhere on screen. |
| **Cowboy hat** | A shaded, two-tone brown hat locked to the skull — it turns, rolls, and squashes with the ball instead of floating above it. |
| **15 expressive moves** | Idle, Thinking, Wink, Wide eyes, Alert, Notification, Exclamation, Sleep, Egg, Hexagon, Play, Orbit, Swirl, Burst, and Comet. See [the moves](#the-moves). |
| **Petting** | Click to pet. Quick repeated pets escalate Pip from happy to enjoying to excited, with matching moves and chirps. |
| **Mood and sleep** | Ignore Pip and it gets sleepy, then falls asleep. Poke a sleeping Pip and it wakes with a startled reaction. |
| **Speech bubbles** | Replies and local reactions appear beside the ball, on whichever side it is facing. |
| **Panel icon** | The same moves play in a tiny panel icon, so Pip stays lively even when the desktop is full. |
| **Remembers you** | Affection, pet count, and last interaction are stored in the widget configuration and survive restarts. |
| **Customisable** | Shell, face, accent, and screen colours are plain hex fields; affection, sleep timing, sounds, and voice behaviour are adjustable. |

### Voice and intelligence

| | |
| --- | --- |
| **Double-tap conversation** | Double-click Pip once and start talking. Speech-to-text, the Gemini reply, and the spoken answer all happen in one continuous interaction. |
| **Automatic turn taking** | Silero VAD notices when you stop speaking, usually after about 0.8 seconds, and finishes the utterance on its own. A second double-click sends early. Conversation follow-up reopens the microphone for six seconds after each reply. |
| **Local speech-to-text** | Microphone audio is transcribed with `faster-whisper` on the CPU. The recording never leaves the machine. |
| **Gemini brain** | Gemini returns a short spoken reply plus an emotion tag, so the face matches what Pip is saying. The backend keeps a small plain-text conversation history; tool calls and their responses are never stored. |
| **Natural local voice** | Kokoro-82M is the default voice engine: free, offline, Apache-2.0, and considerably more natural than a classic formant synthesiser. Piper is the fast local fallback; ElevenLabs is optional. |
| **Desktop tools** | When you ask for something actionable, Gemini can call a fixed local allowlist: open a website, set the volume, control media, take a screenshot, set a timer, or read the clock. |
| **Graceful degradation** | If the backend is not running, Pip still works as a silent desktop pet and explains that its brain is offline. If a cloud voice is unavailable, it falls back to local speech instead of going silent. |

### Engineering

| | |
| --- | --- |
| **Pure QML widget** | No images, no C++, no compiled plugin, and no build step. `Face.qml` is a self-contained Qt Quick item. |
| **Local-first by default** | The widget has no accounts, analytics, or telemetry. With voice disabled it opens no network connection at all. |
| **Reproducible backend** | Dependencies are locked with `uv.lock`; `uv` also fetches Python 3.13 automatically because `kokoro-onnx` does not support Python 3.14 yet. |
| **Downloaded on demand** | Whisper, Kokoro, and Piper models are fetched on first use into ignored runtime directories, keeping the repository small. |
| **Systemd user service** | One optional helper installs the backend as a user service that starts with your graphical session. |

## Compatibility

| | |
| --- | --- |
| **Operating system** | Linux on any distribution. |
| **Desktop** | KDE Plasma **6.0 or newer** — Arch, Fedora, KDE neon, openSUSE, Debian/Ubuntu KDE flavours, etc. |
| **Session** | Wayland or X11. |
| **Widget tooling** | `kpackagetool6`, usually provided by the distribution's Plasma development package. |
| **Widget runtime** | Python 3 standard library only, used by the installer to regenerate the chirps. |
| **Backend runtime** | `uv`, PipeWire or PulseAudio (`parec`, `paplay`), and a Gemini API key. Python 3.13 is installed automatically by `uv`. |
| **Disk space** | Roughly 350–400 MB for the Whisper, Kokoro, and Piper models, downloaded once. |
| **Optional** | `xdotool` for additional global cursor support on some Wayland setups. |

Pip is a Plasma applet, so it will not load on GNOME, Cinnamon, XFCE, MATE,
Budgie, or any other desktop that is not built on Plasma's widget framework. It
does not run on Windows or macOS.

## Gallery

<div align="center">

<img src="docs/screenshot-emotions.png" alt="Pip in a range of moods and expressions" width="820">

<sub>Neutral · happy · love · excited · surprised · thinking · enjoying · sleeping</sub>

</div>

## Install

### 1. Install the widget

```bash
git clone https://github.com/mavreign45/pippy-desktop-app.git
cd pippy-desktop-app
./scripts/install.sh
```

Then right-click the desktop → **Add Widgets** → search for **Pip**. A square
size of roughly 180–260 px looks best; the face scales cleanly above that.

The installer is safe to re-run. It detects an existing installation and updates
it in place, keeping your settings. It also regenerates the sound files using
Python's standard library, so there is nothing to `pip install`.

### 2. Set up the voice backend (optional)

```bash
cd backend
./run.sh --check   # first run downloads Whisper and the Kokoro voice
./run.sh
```

The first start downloads the models into `backend/models/` and begins listening
on `ws://127.0.0.1:8787/ws`. The widget connects automatically when voice is
enabled.

Add a Gemini API key first. The helper stores it with `chmod 600` in
`~/.config/pip/gemini.key` and restarts the service if one is installed:

```bash
# from the project root
./scripts/set-gemini-key.sh
```

You can also export `GEMINI_API_KEY` in the environment instead.

### 3. Start the backend automatically

```bash
./scripts/install-backend-service.sh
systemctl --user enable --now pip-backend.service
journalctl --user -u pip-backend.service -f   # follow the log
```

### Update

```bash
git pull
./scripts/install.sh
systemctl --user restart plasma-plasmashell.service
```

Plasma loads QML at startup, so restart the shell after updating the widget.

### Uninstall

```bash
kpackagetool6 -t Plasma/Applet -r org.mavreign.pip

systemctl --user disable --now pip-backend.service
rm -f ~/.config/systemd/user/pip-backend.service
systemctl --user daemon-reload
```

Remove the widget from the desktop first if Plasma asks.

## Usage

| Action | Result |
| --- | --- |
| **Click** | Pet Pip. A single click pets; quick repeated clicks escalate the mood and the move. |
| **Hover** | Pip's eyes and the whole ball follow your pointer over the widget. |
| **Double-click** | Start talking. Double-click again to stop and send early. With the backend running, speaking also stops by itself about 0.8 s after you finish. |
| **Keep talking** | For six seconds after a reply, conversation follow-up reopens the microphone so you can answer without touching Pip. Turn it off in the voice settings. |
| **Press and hold, then drag** | Move the desktop widget. Plasma's own edit mode uses this gesture, so it does not conflict with petting. |
| **Right-click** | Open the widget menu, including **Configure Pip…** and the move list. |
| **Wake** | Poke a sleeping Pip and it wakes with a startled reaction. |

If the backend is not running, double-clicking shows *“my brain is offline.
start the Pip backend?”* and nothing else breaks.

## Settings

Right-click → **Configure Pip…**, or open the desktop's widget settings.

| Group | Setting | Default | Notes |
| --- | --- | --- | --- |
| Personality | **Affection** | 55 / 100 | Higher affection means happier reactions and more playful moves. |
| Personality | **Gets sleepy after** | 5 min | Idle time before the sleepy mood. |
| Personality | **Falls asleep after** | 10 min | Idle time before full sleep. |
| Personality | **Reset mood** | — | Restores affection to 55 and the timers to 5 / 10 minutes. |
| Voice | **Voice** | On | Enables double-click talking. Requires the backend. |
| Voice | **Follow the global cursor** | On | Lets the ball track the pointer anywhere on screen. Requires the backend's cursor bridge. |
| Voice | **Backend** | `ws://127.0.0.1:8787/ws` | WebSocket address of the optional voice backend. |
| Voice | **Keep listening after replies** | On | Reopens the microphone for a few seconds after each spoken answer. |
| Sound and colour | **Chirps** | On | Generated sounds for petting, waking, sleeping, and errors. |
| Sound and colour | **Shell colour** | `#050506` | The ball's body. |
| Sound and colour | **Face colour** | `#f8f6ef` | Eyes and mouth. |
| Sound and colour | **Accent colour** | `#f8f6ef` | Highlights and accents. |
| Sound and colour | **Screen colour** | `#000000` | The dark screen behind the face. |
| Sound and colour | **Reset appearance** | — | Restores the default palette. |

All colours are plain hex strings, so any palette works.

## The moves

Pip plays these from the menu, when petted, when woken, and at random when it
has been idle for a while.

| Move | What it does |
| --- | --- |
| **Idle** | A gentle float with a slow blink. |
| **Thinking** | Looks up, sways, and shows thought dots. |
| **Wink** | One eye closes with a little tilt. |
| **Wide eyes** | Eyes open wide and hold. |
| **Alert** | Wide eyes, a quick stretch, and a startled tremble. |
| **Notification** | A ring ripples out while it bounces twice. |
| **Exclamation** | A surprised hop with an open mouth. |
| **Sleep** | Droops forward with closed eyes and drifting “z”s. |
| **Egg** | Stretches into an egg, holds, then wobbles back. |
| **Hexagon** | Turns in six 60° facets. |
| **Play** | Rolls one way, hops, rolls back, and settles. |
| **Orbit** | Travels a small loop while it spins. |
| **Swirl** | Spins while dots circle it. |
| **Burst** | Pops out and throws dots outward. |
| **Comet** | Dashes sideways with a trail and glides back. |

## Voice pipeline

```text
double-tap Pip
    → parec (16 kHz mono, 150 Hz high-pass)
    → Silero VAD notices when you stop speaking
    → faster-whisper transcribes locally
    → Gemini returns {"reply": "...", "emotion": "..."}
    → local desktop tools run if requested
    → Kokoro / Piper / ElevenLabs speaks the reply
    → the face shows the matching emotion
```

1. **Record.** `parec` captures mono 16 kHz audio. A 150 Hz high-pass filter
   removes fan rumble and desk thumps before the VAD sees them.
2. **Detect the end.** Silero VAD scores the live microphone; after roughly
   0.8 s without speech, the utterance is finished automatically. A 30 s cap is
   a safety net, not the normal turn length.
3. **Transcribe.** `faster-whisper` runs locally on the CPU. Microphone audio is
   never uploaded.
4. **Think.** Gemini receives the transcript, a short conversation history, and
   a strict JSON schema. It returns one or two short spoken sentences and an
   emotion name for the face.
5. **Act.** If you asked Pip to do something on the desktop, Gemini may call one
   of the local tools. The result goes back to Gemini so the final reply can
   confirm what actually happened.
6. **Speak.** Kokoro synthesises the reply locally and the backend streams the
   face state back to the widget while the audio plays.

Conversation history is deliberately small: only plain text turns are stored.
Tool calls and their responses are not remembered, and persisted history is
sanitised on load and save so a stale tool turn cannot poison later requests.

## Voice engines

| Engine | Runs locally | Cost | Notes |
| --- | --- | --- | --- |
| **Kokoro-82M** | Yes | Free | Default. Apache-2.0, ~140 MB, natural female voices, CPU synthesis. Requires Python 3.13 via `uv`. |
| **Piper** | Yes | Free | Fast fallback. ~60 MB per voice; `en_US-hfc_female-medium` and `en_GB-jenny_dioco-medium` are good female options. |
| **ElevenLabs** | No | Free tier or paid | Optional cloud voice. Streams PCM, sounds very natural, and receives only the reply text. |
| **espeak-ng** | Yes | Free | Robotic last resort; used only if the other engines fail. |

The fallback order is **Kokoro → Piper → espeak-ng** when Kokoro is selected,
and **ElevenLabs → Piper → espeak-ng** when ElevenLabs is selected. A missing
model, missing key, exhausted quota, or failed request is logged and the next
engine takes over instead of leaving Pip silent.

### Choose a Kokoro voice

```bash
cd backend
./run.sh --voices
```

The current voice is marked. Then edit `backend/config.toml`:

```toml
[tts]
engine = "kokoro"
volume = 0.9

[tts.kokoro]
voice = "af_heart"
lang = "en-us"
speed = 1.0
```

`af_heart` is the default showcase voice. `af_bella`, `af_nicole`, `af_sarah`,
and `af_sky` are other American female voices; `bf_emma` is a soft British
alternative. Keep `lang` matched to the voice (`en-us` or `en-gb`).

### Use Piper instead

```toml
[tts]
engine = "piper"
voice = "en_US-hfc_female-medium"
```

Piper is lighter and faster on low-power CPUs. The voice file is downloaded on
first use.

### Use ElevenLabs

```bash
./scripts/set-elevenlabs-key.sh
cd backend && ./run.sh --voices
```

Set the engine and copy a voice ID:

```toml
[tts]
engine = "elevenlabs"

[tts.elevenlabs]
voice_id = "<id from ./run.sh --voices>"
```

ElevenLabs bills per character. Pip's replies are short, so a conversation of a
few hundred characters costs well under a cent. The reply text is the only
thing sent to ElevenLabs; microphone audio and transcripts stay local.
`backend/README.md` covers every ElevenLabs setting.

## Configuration

The backend reads `backend/config.toml`. The main sections are:

| Section | Purpose |
| --- | --- |
| `[server]` | WebSocket host and port. Defaults to loopback on port 8787. |
| `[audio]` | Microphone source and high-pass cutoff. |
| `[cursor]` | Global cursor polling interval and enable flag. |
| `[stt]` | Whisper model, device, compute type, and VAD floor. |
| `[brain]` | `gemini`, `opencode`, or `echo`. |
| `[brain.gemini]` | Gemini model, fallback models, thinking level, timeout, and history size. |
| `[tts]` | Voice engine, Piper fallback voice, and playback volume. |
| `[tts.kokoro]` | Kokoro voice, language, speed, and model download URLs. |
| `[tts.elevenlabs]` | Optional key, voice ID, model, streaming format, and delivery settings. |
| `[tools]` | Enable or disable the local desktop allowlist and set the screenshot directory. |

`backend/README.md` is the full reference, including every environment
override, model choice, and troubleshooting note.

The widget settings are described in [Settings](#settings). They live in the
plasmoid configuration, not in `config.toml`.

## Desktop tools

When the Gemini brain is active, Pip can perform a fixed set of local actions:

| Tool | Action |
| --- | --- |
| `open_website` | Open an `http` or `https` URL in the default browser. |
| `set_volume` | Set the default output volume, clamped to 0–100. |
| `media_control` | Play, pause, next, previous, or stop via `playerctl` or MPRIS. |
| `take_screenshot` | Save a PNG under `[tools].screenshot_dir`. |
| `set_timer` | Schedule a desktop notification through a transient systemd user unit. |
| `get_current_time` | Return the local date and time. |

Every action validates its arguments, uses an argument list rather than a shell,
and checks that the underlying program exists before offering the tool. There is
no arbitrary command execution. Screenshots stay local and are never uploaded.
Disable the whole set with:

```toml
[tools]
enabled = false
```

## Privacy and security

- **Microphone audio never leaves the machine.** It is captured in memory for
  one utterance and never written to disk.
- **Only text reaches Gemini:** the transcript, a short conversation history,
  and the results of any desktop tools you explicitly triggered. Google's Gemini
  API terms apply to that text.
- **Local voices stay local.** With Kokoro or Piper, the reply text never leaves
  the machine. With ElevenLabs, only the reply text is sent for synthesis.
- **No analytics, accounts, or telemetry.** The widget's only network connection
  is the WebSocket to the backend URL in its settings, which defaults to
  `127.0.0.1`.
- **Loopback by default.** The backend WebSocket binds to `127.0.0.1`.
- **Keys stay outside the repository.** Gemini and ElevenLabs keys are stored
  under `~/.config/pip/` with `chmod 600` and are ignored by Git.
- **Tool actions are bounded.** No shell, no arbitrary commands, and no screen
  contents sent to Gemini. Screenshots are saved locally.

## Project layout

```text
plasmoid/
  metadata.json              Plasma package metadata
  contents/
    config/
      main.xml               KConfigXT settings schema
      config.qml             settings category list
    ui/
      main.qml               shell, personality, interaction, WebSocket client
      Face.qml               the animated sphere, face, hat, and moves
      configGeneral.qml      settings page
    sounds/                  generated chirps

backend/
  pip_backend/
    audio.py                 parec capture and high-pass filtering
    brain.py                 Gemini brain, history, tools, and JSON replies
    config.py                TOML and environment configuration
    cursor.py                global cursor bridge
    kwin_cursor.py           KWin cursor helper
    main.py                  CLI and --check entry point
    server.py                WebSocket server and conversation state machine
    stt.py                   faster-whisper transcription
    tools.py                 fixed desktop action allowlist
    tts.py                   Kokoro, Piper, ElevenLabs, espeak-ng
    vad.py                   Silero voice activity detection
  kwin/pip-cursor.js         KWin script injected for cursor tracking
  config.toml                default configuration
  pyproject.toml             Python dependencies
  uv.lock                    locked dependency graph
  run.sh                     uv launcher
  models/                    downloaded models (ignored)
  state/                     conversation state (ignored)

preview/
  preview.qml                standalone emotion sheet
  bubble.qml                 speech-bubble preview

scripts/
  install.sh                 install or update the plasmoid
  install-backend-service.sh install the systemd user service
  gen_sounds.py              regenerate the chirps
  set-gemini-key.sh          store the Gemini key safely
  set-elevenlabs-key.sh      store the ElevenLabs key safely
  place-above-media-player.py place Pip above the desktop media player

docs/                        screenshots used by this README
```

## Development

The widget is entirely QML. Edit `plasmoid/contents/ui/Face.qml` for the ball,
face, hat, and moves, or `main.qml` for the shell, interaction, and socket. Then:

```bash
kpackagetool6 -t Plasma/Applet -u plasmoid
systemctl --user restart plasma-plasmashell.service
```

Useful checks:

```bash
# QML syntax and type warnings
qmllint plasmoid/contents/ui/*.qml

# Regenerate the chirps after editing the melodies
python3 scripts/gen_sounds.py

# Render the emotion sheet without installing anything
python3 scripts/gen_sounds.py
qml6 preview/preview.qml
```

The preview writes an emotion sheet to `/tmp/pip-emotions.png` and exits.

For the backend:

```bash
cd backend
uv run python -m pip_backend --check
uv run python -m pip_backend
```

`--check` prints the resolved models, voice engine, brain, key state, and
available audio tools without starting the WebSocket server. `--voices` lists
the voices for the configured speech engine.

There is no compiled plugin and no extra `QML_IMPORT_PATH` to configure.
`Face.qml` is a self-contained item that only needs Qt Quick, which makes it easy
to render offscreen while iterating on the look.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Pip does not appear in **Add Widgets** | Re-run `./scripts/install.sh`, then restart Plasma: `systemctl --user restart plasma-plasmashell.service`. |
| I updated the code but see no change | Plasma caches QML at startup. Restart `plasma-plasmashell.service` after an update. |
| The ball is cut off or too small | Resize the widget. It is designed for roughly 180–260 px; it scales below that, but the face gets cramped. |
| Double-click says the brain is offline | Start the backend with `cd backend && ./run.sh`, or check the backend URL in Pip's settings. |
| “I need a Gemini API key” | Run `./scripts/set-gemini-key.sh` or export `GEMINI_API_KEY`, then restart the backend. |
| “Gemini did not like that request” | Delete `backend/state/gemini.json` to clear the conversation history. The current backend sanitises history, so this is a safe reset. |
| Audio starts long after the reply text | Kokoro is CPU-bound. Check `powerprofilesctl get`; on a laptop, `power-saver` can pin the CPU to 700 MHz. Use `balanced` or `performance` while plugged in, or switch to Piper. |
| A Kokoro voice is rejected | Run `cd backend && ./run.sh --voices`, then use the exact voice name in `[tts.kokoro].voice`. |
| The backend will not start after an update | Make sure `uv` is installed. `./run.sh` will fetch Python 3.13 and synchronise the locked dependencies. |
| No microphone input | Check the default source with `pactl get-default-source` and the level with `pactl get-source-volume @DEFAULT_SOURCE@`. A noisy laptop mic often works better around 60% than at 100%. |
| ElevenLabs falls back to Piper | Check the key, `[tts.elevenlabs].voice_id`, and the account credits. The backend logs the reason and falls back intentionally. |
| Mood is stuck | Use **Reset mood** in the settings, or pet Pip a few times to cheer it up. |
| Colours do not look right | Use hex values with the `#` prefix. **Reset appearance** restores the defaults. |

## Credits

The clay-ball look is inspired by the [Grok Bots](https://grokbots.ai/studio)
avatar style. Pip is an original QML implementation; no assets from it are used
here. The backend uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M),
[Piper](https://github.com/rhasspy/piper), and the Gemini API. Kokoro is
licensed under Apache-2.0; Piper voices carry their own licenses.

## License

[MIT](LICENSE) © Mavreign
