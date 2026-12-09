# Pippy : Desktop App

Pippy is a tiny round desktop companion for KDE Plasma 6. It blinks, follows
your cursor with a 3D clay ball, plays Grok-Bots-style moves, gets happier when
you pet it, and grows sleepy when you ignore it.

It is a Plasma 6 plasmoid written entirely in QML. There are no images, no build
step and no C++.

## Features

- A full clay ball with eyes and mouth on its surface. The ball turns toward
  your cursor and the features bend around its rim.
- 15 moves: Idle, Thinking, Wink, Wide eyes, Alert, Notification, Exclamation,
  Sleep, Egg, Hexagon, Play, Orbit, Swirl, Burst and Comet. Petting and waking
  trigger matching moves, and idle time plays one at random now and then.
- Click to pet. Petting gets happier, then excited, when you pet quickly.
- Ignore it and it gets sleepy, then falls asleep. Poke it and it wakes up.
- A brown cowboy hat that sits on the head and turns with it.
- A speech bubble beside the ball, on the side it faces.
- The panel icon plays the same moves.
- Affection, pet count and last interaction are saved in the widget settings.

## Install

You need KDE Plasma 6 (developed against 6.8) and `kpackagetool6`.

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

## Use

- **Click** Pip to pet it.
- **Double-click** Pip to start talking, then double-click again to send.
  Talking needs the voice backend (see below). Without it Pip says its brain
  is offline.
- **Press and hold, then drag** Pip to move the widget. Plasma's edit mode
  opens with that gesture. If the desktop is locked, use **Right-click
  desktop → Enter Edit Mode** first.
- **Right-click** for the widget menu, including **Configure Pip…**.
- **Settings** control affection, sleep timings, sounds and colours.

## Voice backend

The widget works on its own. Voice input and the cursor-follow bridge need a
separate local backend, which is not part of this repository. When that backend
is not running, Pip still reacts to hover and clicks.

## Layout

```text
plasmoid/
  metadata.json
  contents/
    config/      KConfigXT keys and settings categories
    ui/          main.qml (shell and interaction), Face.qml (the ball),
                 configGeneral.qml (settings page)
    sounds/      generated chirps
scripts/
  install.sh     installs or updates the plasmoid
  gen_sounds.py  regenerates the WAV chirps
```

## License

MIT. See [LICENSE](LICENSE).
