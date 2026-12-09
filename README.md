<div align="center">

<img src="docs/screenshot-desktop.png" alt="Pippy, a glossy clay ball with a brown cowboy hat, sitting on a Plasma desktop and following the pointer" width="880">

# Pippy : Desktop App

**A tiny 3D clay-ball companion for your KDE Plasma 6 desktop.**
It follows your pointer, wears a cowboy hat, plays 15 expressive moves,
and gets happier every time you pet it.

[![License: MIT](https://img.shields.io/badge/license-MIT-2b2b2b.svg)](LICENSE)
[![KDE Plasma 6](https://img.shields.io/badge/KDE%20Plasma-6-1d99f3.svg)](https://kde.org/plasma-desktop/)
[![QML](https://img.shields.io/badge/built%20with-QML-41cd52.svg)](https://doc.qt.io/qt-6/qmlapplications.html)
[![No build step](https://img.shields.io/badge/build-none-8a2be2.svg)](#install)

</div>

---

## Meet Pippy

Pippy is a round, glossy ball with a face. Its eyes and mouth are projected onto
a real sphere — so when it looks at you, the features bend around the rim and
slide out of sight when it turns away. A brown cowboy hat sits on its head and
turns, rolls and squashes with it.

It's pure QML. No images, no C++, no build step, no compilation.

<div align="center">
<img src="docs/screenshot-hero.png" alt="Pippy up close, smiling under its hat" width="260">
</div>

## Features

| | |
| --- | --- |
| **A real 3D ball** | Every feature is projected onto a sphere, with clay shading and soft rim lighting. Face the far side and its eyes genuinely disappear behind the curve. |
| **Cursor aware** | Hover over Pippy and the whole ball turns to follow your pointer, with a 90 ms smoothed gaze. |
| **Cowboy hat** | A shaded, two-tone brown hat with a darker band, locked to the skull so it never floats. |
| **15 moves** | Idle, Thinking, Wink, Wide eyes, Alert, Notification, Exclamation, Sleep, Egg, Hexagon, Play, Orbit, Swirl, Burst, Comet. |
| **Petting** | Click to pet. Pet faster and Pippy escalates from happy to enjoying to excited, each with its own move. |
| **Mood** | Leave it alone and it gets sleepy, then falls asleep. Poke it and it wakes with a start. |
| **Speech bubble** | Replies appear beside the ball, on whichever side it's facing. |
| **Panel icon** | The same moves play in a tiny panel icon, so it stays lively even when the desktop is full. |
| **Remembers you** | Affection, pet count and last interaction are saved in the widget's settings. |

## Gallery

<div align="center">

<img src="docs/screenshot-emotions.png" alt="Pippy in eight moods: neutral, happy, love, excited, surprised, thinking, enjoying and sleeping" width="820">

<sub>Neutral · happy · love · excited · surprised · thinking · enjoying · sleeping</sub>

</div>

## Install

**Requirements:** KDE Plasma 6.0 or newer, and `kpackagetool6` (part of Plasma's
development package).

```bash
git clone https://github.com/mavreign45/pippy-desktop-app.git
cd pippy-desktop-app
./scripts/install.sh
```

Then right-click your desktop, choose **Add Widgets**, and search for **Pippy**.
A square size of about 180–260 px looks best.

Updating later is the same script — it detects an existing install and upgrades
it in place.

To remove it:

```bash
kpackagetool6 -t Plasma/Applet -r org.mavreign.pip
```

## How to play

| Action | Result |
| --- | --- |
| **Click** | Pet Pippy. Quick repeated pets escalate the mood and the moves. |
| **Hover** | Its eyes and the whole ball follow your pointer. |
| **Double-click** | Start talking (needs the optional voice backend). Double-click again to send. |
| **Press and hold, then drag** | Move the widget. Plasma's edit mode opens with this gesture. |
| **Right-click** | The widget menu, including **Configure Pippy…**. |

Settings control affection, sleep timings, sounds and colours.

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

## Voice (optional)

Pippy works completely on its own. Talking needs a small local voice backend
(speech-to-text, a brain, and text-to-speech) which is not part of this
repository. Without it, double-clicking tells you Pippy's brain is offline, and
everything else keeps working.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Pippy doesn't appear in **Add Widgets** | Re-run `./scripts/install.sh`, then restart Plasma: `systemctl --user restart plasma-plasmashell.service`. |
| I updated the code but see no change | Plasma loads QML at startup, so restart `plasma-plasmashell.service` after an update. |
| The ball is cut off or too small | Resize the widget; it scales from 180 px up. |
| No sound | Enable sounds in the widget settings, and check that your system volume isn't muted. |

## Project layout

```text
plasmoid/
  metadata.json          package metadata
  contents/
    config/              settings schema and categories
    ui/                  main.qml        shell and interaction
                         Face.qml        the 3D ball, hat and moves
                         configGeneral.qml  settings page
    sounds/              tiny generated chirps
scripts/
  install.sh             install or update the plasmoid
  gen_sounds.py          regenerate the chirps (standard library only)
docs/                    screenshots
```

## Credits

The clay-ball look is inspired by the [Grok Bots](https://grokbots.ai/studio)
avatar style. Pippy is an original QML implementation — no assets from it are
used here.

## License

[MIT](LICENSE) © Mavreign
