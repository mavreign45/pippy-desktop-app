<div align="center">

<img src="docs/screenshot-desktop.png" alt="Pippy, a glossy clay ball with a brown cowboy hat, sitting on a Plasma desktop and following the pointer" width="880">

# Pippy : Desktop App

**A tiny 3D clay-ball companion for your KDE Plasma 6 desktop.**
It follows your pointer, wears a cowboy hat, plays 15 expressive moves,
and gets happier every time you pet it.

[![License: MIT](https://img.shields.io/badge/license-MIT-2b2b2b.svg)](LICENSE)
[![KDE Plasma 6](https://img.shields.io/badge/KDE%20Plasma-6-1d99f3.svg)](https://kde.org/plasma-desktop/)
[![QML](https://img.shields.io/badge/built%20with-QML-41cd52.svg)](https://doc.qt.io/qt-6/qmlapplications.html)
[![No build step](https://img.shields.io/badge/build-none-8a2be2.svg)](#development)
[![No telemetry](https://img.shields.io/badge/telemetry-none-2b2b2b.svg)](#privacy)

</div>

---

## Meet Pippy

Pippy is a round, glossy ball with a face. Its eyes and mouth are projected onto
a real sphere — so when it looks at you, the features bend around the rim and
slide out of sight when it turns away. A brown cowboy hat sits on its head and
turns, rolls and squashes with it.

It's pure QML. No images, no C++, no compiled extension, no build step. One
widget package that anyone on KDE Plasma 6 can drop onto their desktop.

<div align="center">
<img src="docs/screenshot-hero.png" alt="Pippy up close, smiling under its hat" width="260">
</div>

## Contents

- [Compatibility](#compatibility)
- [Features](#features)
- [Gallery](#gallery)
- [What works without the backend](#what-works-without-the-backend)
- [Install](#install)
- [How to play](#how-to-play)
- [Settings](#settings)
- [The moves](#the-moves)
- [Voice backend (optional)](#voice-backend-optional)
- [Troubleshooting](#troubleshooting)
- [Project layout](#project-layout)
- [Development](#development)
- [Privacy](#privacy)
- [Credits](#credits)
- [License](#license)

## Compatibility

| | |
| --- | --- |
| **Operating system** | Linux. Any distribution. |
| **Desktop** | KDE Plasma **6.0 or newer** — Arch, Fedora, KDE neon, openSUSE, Debian/Ubuntu KDE flavours, etc. |
| **Session** | Wayland or X11. |
| **Packaging tool** | `kpackagetool6`, part of Plasma's development package. |
| **Python** | Python 3, standard library only. Used by the installer to regenerate the sounds. |
| **Build tools** | None. No C++, no compiler, no CMake, no pip packages. |
| **Permissions** | None beyond installing the widget. No root, no daemons. |

Pippy is a Plasma applet, so it **will not load** on GNOME, Cinnamon, XFCE,
MATE, Budgie, or any other desktop that isn't built on Plasma's widget
framework. It doesn't run on Windows or macOS either.

## Features

| | |
| --- | --- |
| **A real 3D ball** | Every feature is projected onto a sphere with clay shading and soft rim lighting. Turn the far side to the viewer and its eyes genuinely disappear behind the curve. |
| **Cursor aware** | Hover over Pippy and the whole ball turns to follow your pointer, with smoothed gaze and a blink. |
| **Cowboy hat** | A shaded, two-tone brown hat with a darker band, locked to the skull so it never floats — it turns, rolls and squashes with the ball. |
| **15 moves** | A full set of expressive animations, from a sleepy blink to a comet dash. See [the moves](#the-moves). |
| **Petting** | Click to pet. Quick repeated pets escalate the mood and play a matching move. |
| **Mood** | Leave it alone and it gets sleepy, then falls asleep. Poke it and it wakes with a start. |
| **Speech bubble** | Replies appear beside the ball, on whichever side it's facing. |
| **Panel icon** | The same moves play in a tiny panel icon, so it stays lively even when the desktop is full. |
| **Remembers you** | Affection, pet count and last interaction are saved in the widget settings and survive restarts. |
| **Chirps** | Tiny generated chiptune sounds for petting, waking, sleeping and errors. Optional. |
| **Customisable** | Shell, face, accent and screen colours are plain hex fields; mood timing and affection are adjustable. |
| **Offline** | No accounts, no telemetry, no network calls unless you run the optional voice backend. |

## Gallery

<div align="center">

<img src="docs/screenshot-emotions.png" alt="Pippy in eight moods: neutral, happy, love, excited, surprised, thinking, enjoying and sleeping" width="820">

<sub>Neutral · happy · love · excited · surprised · thinking · enjoying · sleeping</sub>

</div>

## What works without the backend

Pippy is a complete widget on its own. The voice features are the only optional
part, and they fail politely.

| Works with just the widget | Needs the optional voice backend |
| --- | --- |
| The ball, the hat, and every move | Double-click to talk |
| Hover gaze — the ball follows your pointer over it | Speech-to-text and spoken replies |
| Petting, affection and moods | Global cursor following anywhere on screen |
| Sleep and wake timings | |
| Speech bubbles for local reactions | |
| Panel icon | |
| Sounds and colours | |
| Saved settings | |

If the backend isn't running, double-clicking shows *"my brain is offline.
start the Pip backend?"* and nothing else breaks.

## Install

**You need:** KDE Plasma 6.0+ and `kpackagetool6`. On most distros the tool ships
with Plasma's development package (`plasma-workspace-dev`, `plasma-devel`,
`kf6-kpackage`, or similar depending on the distribution).

```bash
git clone https://github.com/mavreign45/pippy-desktop-app.git
cd pippy-desktop-app
./scripts/install.sh
```

Then right-click your desktop, choose **Add Widgets**, and search for **Pippy**.
A square size of about 180–260 px looks best; it scales cleanly from 180 px up.

The installer is safe to re-run: it detects an existing install and updates it in
place, keeping your settings. It also regenerates the sound files with Python's
standard library, so there is nothing to pip install.

### Update

```bash
cd pippy-desktop-app
git pull
./scripts/install.sh
```

Plasma loads QML at startup, so after an update restart the shell to see changes:

```bash
systemctl --user restart plasma-plasmashell.service
```

### Uninstall

```bash
kpackagetool6 -t Plasma/Applet -r org.mavreign.pip
```

Your desktop layout entry disappears with the package; remove the widget from the
desktop first if Plasma asks.

## How to play

| Action | Result |
| --- | --- |
| **Click** | Pet Pippy. A single click pets; quick repeated clicks escalate the mood and the move. |
| **Hover** | Its eyes and the whole ball follow your pointer over the widget. |
| **Double-click** | Start talking. Double-click again to stop and send. With the voice backend, talking also stops by itself about 1.2 s after you stop speaking, and there is a 30 s safety cap. |
| **Press and hold, then drag** | Move the widget. Plasma's own edit mode opens with this gesture, so it can't conflict with petting. |
| **Right-click** | The widget menu, including **Configure Pippy…** and the moves. |
| **Wake** | Poke a sleeping Pippy and it wakes with a startled move. |

## Settings

Right-click → **Configure Pippy…**, or the desktop's widget settings.

| Group | Setting | Default | Notes |
| --- | --- | --- | --- |
| Personality | **Affection** | 55 / 100 | Higher affection means happier reactions and more playful moves. |
| Personality | **Gets sleepy after** | 5 min | Idle time before the sleepy mood. |
| Personality | **Falls asleep after** | 10 min | Idle time before full sleep. |
| Personality | **Reset mood** | — | Restores affection to 55 and the timers to 5 / 10 minutes. |
| Voice | **Voice** | On | Enables double-click talking. Requires the backend. |
| Voice | **Follow the global cursor** | On | Lets the ball track the pointer anywhere on screen. Requires the backend's cursor bridge. |
| Voice | **Backend** | `ws://127.0.0.1:8787/ws` | WebSocket address of the optional voice backend. |
| Sound and colour | **Chirps** | On | Little generated sounds for petting, waking, sleeping and errors. |
| Sound and colour | **Shell colour** | `#050506` | The ball's body. |
| Sound and colour | **Face colour** | `#f8f6ef` | Eyes and mouth. |
| Sound and colour | **Accent colour** | `#f8f6ef` | Highlights and accents. |
| Sound and colour | **Screen colour** | `#000000` | The dark screen behind the face. |
| Sound and colour | **Reset appearance** | — | Restores the default palette. |

All values are plain hex strings, so any colour works — try a teal shell if you
want to upset the cowboy.

## The moves

Pippy plays these from the menu, when petted, when woken, and at random when it
has been idle for a while.

| Move | What it does |
| --- | --- |
| **Idle** | A gentle float with a slow blink. |
| **Thinking** | Looks up, sways, and shows thought dots. |
| **Wink** | One eye closes with a little tilt. |
| **Wide eyes** | Eyes open wide and hold. |
| **Alert** | Wide eyes, a quick stretch and a startled tremble. |
| **Notification** | A ring ripples out while it bounces twice. |
| **Exclamation** | A surprised hop with an open mouth. |
| **Sleep** | Droops forward with closed eyes and drifting "z"s. |
| **Egg** | Stretches into an egg, holds, then wobbles back. |
| **Hexagon** | Turns in six 60° facets. |
| **Play** | Rolls one way, hops, rolls back and settles. |
| **Orbit** | Travels a small loop while it spins. |
| **Swirl** | Spins while dots circle it. |
| **Burst** | Pops out and throws dots outward. |
| **Comet** | Dashes sideways with a trail and glides back. |

## Voice backend (optional)

Talking is the one feature that isn't in this repository. Pippy talks to a small
local WebSocket backend — speech-to-text, a brain, and text-to-speech — that you
run yourself. By default that's `ws://127.0.0.1:8787/ws`.

What the flow looks like when it's running:

1. Double-click Pippy. It plays its listening chirp and starts recording.
2. Speak. When you stop, the backend notices the silence about 1.2 s later, stops
   recording, transcribes, and replies.
3. Pippy shows the reply in a speech bubble and speaks it, then settles back into
   its idle animation.

The backend is deliberately out of scope for this repo: it pulls in audio and
speech dependencies that a pure widget shouldn't require. Everything the widget
needs is the WebSocket URL in the settings. If you'd rather not run it, turn
**Voice** off and Pippy is still fully alive.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Pippy doesn't appear in **Add Widgets** | Re-run `./scripts/install.sh`, then restart Plasma: `systemctl --user restart plasma-plasmashell.service`. |
| I updated the code but see no change | Plasma caches QML at startup. Restart `plasma-plasmashell.service` after an update. |
| The ball is cut off or too small | Resize the widget. It's designed for roughly 180–260 px; it scales below that but the face gets cramped. |
| No sound | Enable **Chirps** in the widget settings, and check the system volume isn't muted. |
| Double-click says the brain is offline | That's expected without the voice backend. Everything else still works. |
| The eyes only follow while hovering | Global cursor following needs the backend's cursor bridge; without it Pippy follows the pointer over the widget only. |
| Colours don't look right | Use hex values with the `#` prefix in the settings. **Reset appearance** restores the defaults. |
| Mood is stuck | Use **Reset mood** in the settings, or pet it a few times to cheer it up. |

## Project layout

```text
plasmoid/
  metadata.json          package metadata
  contents/
    config/              settings schema and categories
    ui/                  main.qml            shell and interaction
                         Face.qml            the 3D ball, hat and moves
                         configGeneral.qml   settings page
    sounds/              tiny generated chirps
scripts/
  install.sh             install or update the plasmoid
  gen_sounds.py          regenerate the chirps (standard library only)
docs/                    screenshots
```

## Development

Everything is QML. Edit `plasmoid/contents/ui/Face.qml` (the ball, the 3D
projection and the hat) or `main.qml` (the shell, interaction and socket), then:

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
```

There is no compiled plugin and no extra `QML_IMPORT_PATH` to configure.
`Face.qml` is a self-contained `Item` that only needs QtQuick, which makes it
easy to render offscreen while you iterate on the look.

## Privacy

Pippy has no accounts, no analytics and no telemetry. Its only network activity
is a WebSocket to the backend URL in its settings, which defaults to your own
machine at `127.0.0.1:8787`. With **Voice** and **Follow the global cursor**
switched off, it opens no connection at all. Audio for the voice feature is
transcribed locally by that backend; only the transcript text is passed to the
brain you point it at.

## Credits

The clay-ball look is inspired by the [Grok Bots](https://grokbots.ai/studio)
avatar style. Pippy is an original QML implementation — no assets from it are
used here.

## License

[MIT](LICENSE) © Mavreign
