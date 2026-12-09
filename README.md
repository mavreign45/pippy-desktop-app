<div align="center">

<img src="docs/screenshot-hero.png" alt="Pippy the clay ball wearing a brown cowboy hat" width="300">

# Pippy : Desktop App

**A tiny 3D clay-ball companion for your KDE Plasma desktop.**
It turns toward your cursor, wears a cowboy hat, plays 15 expressive moves,
and gets happier every time you pet it.

[![License: MIT](https://img.shields.io/badge/license-MIT-2b2b2b.svg)](LICENSE)
[![Plasma 6](https://img.shields.io/badge/KDE%20Plasma-6-1d99f3.svg)](https://kde.org/plasma-desktop/)
[![QML](https://img.shields.io/badge/built%20with-QML-41cd52.svg)](https://doc.qt.io/qt-6/qmlapplications.html)
[![No build step](https://img.shields.io/badge/build-none-8a2be2.svg)](#install)

</div>

---

## Meet Pippy

Pippy is a round, glossy ball with a face. Its eyes and mouth sit on the surface
of a real sphere, so when it looks at you the features bend around its rim and
slide out of sight when it turns away. A brown cowboy hat sits on its head and
turns with it.

It is pure QML. No images, no C++, no build step.

## Gallery

<div align="center">

<img src="docs/screenshot-emotions.png" alt="Pippy in eight emotions: neutral, happy, love, excited, surprised, thinking, enjoying and sleeping" width="760">

<sub>Neutral · happy · love · excited · surprised · thinking · enjoying · sleeping</sub>

</div>

## Features

| | |
| --- | --- |
| **3D ball** | Eyes and mouth are projected onto a sphere. The ball turns toward your cursor, and features fade over the rim. |
| **Cowboy hat** | A lit, two-tone brown hat with a darker band, fixed to the head so it turns, rolls and squashes with Pippy. |
| **15 moves** | Idle, Thinking, Wink, Wide eyes, Alert, Notification, Exclamation, Sleep, Egg, Hexagon, Play, Orbit, Swirl, Burst and Comet. |
| **Petting** | Click to pet. Pet faster and Pippy goes from happy to enjoying to excited, with a matching move each time. |
| **Mood** | Ignore it and it gets sleepy, then falls asleep. Poke it and it wakes up startled. |
| **Speech bubble** | Short replies appear beside the ball, on the side it faces. |
| **Panel icon** | The same moves play in the panel, so it stays lively in a tiny icon. |
| **Remembers you** | Affection, pet count and last interaction are saved in the widget settings. |

## The moves

Pippy plays these from the menu, on petting, on waking, and at random when it
is idle for a while.

| Move | What it does |
| --- | --- |
| **Idle** | A gentle float with a blink. |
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

## Install

You need **KDE Plasma 6** (developed on 6.8) and `kpackagetool6`.

```bash
git clone https://github.com/<your-account>/pippy-desktop-app.git
cd pippy-desktop-app
./scripts/install.sh
```

Then right-click the desktop, choose **Add Widgets**, and search for **Pip**.
A square widget of about 180–260 px looks best.

To remove it:

```bash
kpackagetool6 -t Plasma/Applet -r org.mavreign.pip
```

## How to play

| Action | Result |
| --- | --- |
| **Click** | Pet Pippy. Quick repeated pets escalate the mood and the moves. |
| **Hover** | The eyes and ball follow your pointer. |
| **Double-click** | Start talking. Double-click again to send. |
| **Press and hold, then drag** | Move the widget. Plasma's edit mode opens with this gesture. |
| **Right-click** | The widget menu, including **Configure Pip…**. |

Settings control affection, sleep timings, sounds and colours.

## Voice (optional)

Pippy works fully on its own. Talking needs a small local voice backend, which
is not part of this repository. Without it, double-clicking shows that Pippy's
brain is offline, and everything else keeps working.

## Project layout

```text
plasmoid/
  metadata.json
  contents/
    config/      settings keys and categories
    ui/          main.qml (shell and interaction)
                 Face.qml (the 3D ball, hat and moves)
                 configGeneral.qml (settings page)
    sounds/      generated chirps
scripts/
  install.sh     installs or updates the plasmoid
  gen_sounds.py  regenerates the chirps
docs/            screenshots
```

## Credits

The clay-ball look is inspired by the [Grok Bots](https://grokbots.ai/studio)
avatar style. Pippy is an original QML implementation.

## License

MIT. See [LICENSE](LICENSE).
