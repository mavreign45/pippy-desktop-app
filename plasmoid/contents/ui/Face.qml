/*
    Pip's face. A pure QML, resolution-independent ball with a face.

    The face sits on a sphere. Its features are projected through a rotation
    matrix, so the ball turns toward the cursor and the eyes and mouth bend
    around its surface and disappear over the rim. The Grok Bots Studio moves
    (idle, thinking, wink, ... comet) play on the ball and its features.

    Emotions: neutral, happy, enjoying, excited, surprised, sleepy, sleeping,
              listening, thinking, sad, love, dizzy
    Moves:    idle, thinking, wink, wide, alert, notification, exclamation,
              sleep, egg, hexagon, play, orbit, swirl, burst, comet
*/

pragma ComponentBehavior: Bound

import QtQuick

Item {
    id: face

    property string emotion: "neutral"
    property color bodyColor: "#050506"
    property color faceColor: "#f8f6ef"
    property color accentColor: "#f8f6ef"
    property color screenColor: "#000000"

    property bool talking: false
    property bool listening: false
    property bool thinking: false
    property bool hovered: false
    property bool gazeLocked: false

    property real blink: 0
    property real mouthOpen: 0
    property real gazeX: 0
    property real gazeY: 0
    property real pulse: 0
    property real reaction: 0
    property real idlePhase: 0

    // Ball moves. Positions are in face units (100 = full diameter); angles in degrees.
    property real rollX: 0
    property real hopY: 0
    property real shiverX: 0
    property real orbitAmount: 0
    property real orbitPhase: 0
    property real squashX: 1
    property real squashY: 1
    property real spin: 0
    property real wobbleRoll: 0
    property real moveSway: 0
    property real swayPhase: 0
    property real spinPhase: 0
    property real thoughtAmount: 0
    property real wideAmount: 0
    property real winkAmount: 0
    property real exclaimAmount: 0
    property real sleepMove: 0
    property real ringPhase: 0
    property real burstPhase: 0
    property real swirlAmount: 0
    property real swirlPhase: 0
    property real trailAmount: 0

    // Continuous pose values make emotion changes morph instead of snapping.
    property real eyeHeight: 20
    property real eyeWidth: 12.8
    property real eyeTilt: 0
    property real closedAmount: 0
    property real heartAmount: 0
    property real dizzyAmount: 0
    property real pupilAmount: 0
    property real browSadAmount: 0
    property real smileAmount: 0
    property real frownAmount: 0
    property real mouthFillAmount: 0
    property real surpriseAmount: 0
    property real thinkingMouthAmount: 0
    property real listeningMouthAmount: 0
    property real blushAmount: 0
    property real sparkleAmount: 0
    property real ringAmount: 0
    property real speechRingAmount: 0

    property real droop: (asleep ? 14 : (emotion === "sleepy" ? 6 : 0)) + sleepMove * 12

    readonly property bool asleep: emotion === "sleeping"
    readonly property bool sleepShown: asleep || sleepMove > 0.5
    readonly property real diameter: Math.min(width, height)
    readonly property real ballRadius: 47.5
    readonly property real breathe: Math.sin(idlePhase * Math.PI * 2) * (asleep ? 0.025 : 0.008)
    readonly property real talkSquash: talking ? 1 - mouthOpen * 0.03 : 1
    readonly property real orbitX: orbitAmount * 9 * Math.sin(orbitPhase * Math.PI * 2)
    readonly property real orbitY: -orbitAmount * 4.5 * Math.cos(orbitPhase * Math.PI * 2)
    readonly property real rollTravel: rollX + orbitX
    readonly property real travelX: rollTravel + shiverX
    readonly property real travelY: hopY + orbitY

    readonly property real yawDeg: gazeX * 24.0 + spin
                                   + dizzyAmount * spinPhase * 360
                                   + (thinkingMouthAmount + moveSway) * 7 * Math.sin(swayPhase * Math.PI * 2)
    readonly property real pitchDeg: gazeY * 18.0 + droop - thoughtAmount * 6
    // Rolling without slipping: the surface turns by distance / radius.
    readonly property real rollDeg: -gazeX * 3.0 + wobbleRoll
                                    - rollTravel * 180 / (Math.PI * ballRadius)
    readonly property var orientation: rotationMatrix(yawDeg, pitchDeg, rollDeg)

    function multiply(a, b) {
        const out = [];
        for (let i = 0; i < 3; i++) {
            for (let j = 0; j < 3; j++) {
                out.push(a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j]);
            }
        }
        return out;
    }

    // Yaw (turn), then pitch (nod), then roll (spin about the view axis).
    function rotationMatrix(yawDeg, pitchDeg, rollDeg) {
        const y = yawDeg * Math.PI / 180;
        const p = pitchDeg * Math.PI / 180;
        const r = rollDeg * Math.PI / 180;
        const ry = [Math.cos(y), 0, Math.sin(y), 0, 1, 0, -Math.sin(y), 0, Math.cos(y)];
        const rx = [1, 0, 0, 0, Math.cos(p), -Math.sin(p), 0, Math.sin(p), Math.cos(p)];
        const rz = [Math.cos(r), -Math.sin(r), 0, Math.sin(r), Math.cos(r), 0, 0, 0, 1];
        return multiply(rz, multiply(rx, ry));
    }

    // Projects a point of the face plane onto the turned ball. Returns screen
    // position in face units and depth z (positive faces the viewer).
    function sphereAt(x, y) {
        const u = (x - 50) / ballRadius;
        const v = (50 - y) / ballRadius;
        const w = Math.sqrt(Math.max(0, 1 - u * u - v * v));
        const m = orientation;
        const px = m[0] * u + m[1] * v + m[2] * w;
        const py = m[3] * u + m[4] * v + m[5] * w;
        const pz = m[6] * u + m[7] * v + m[8] * w;
        return { x: 50 + ballRadius * px, y: 50 - ballRadius * py, z: pz };
    }

    // Cowboy hat on the head. Its normal points up and a little toward the
    // viewer, so the brim sits above the eyes and the crown rises from the top.
    readonly property real hatTilt: -18 * Math.PI / 180
    readonly property var hatNormal: [0, Math.cos(hatTilt), Math.sin(hatTilt)]
    readonly property var hatAxisX: [1, 0, 0]
    readonly property var hatAxisY: [0, Math.sin(hatTilt), -Math.cos(hatTilt)]
    readonly property var hatLight: [-0.45, 0.55, 0.7]

    // Unit direction at angle `theta` around the hat axis, `angle` away from the
    // hat's top.
    function hatDirection(theta, angle) {
        const c = Math.cos(theta);
        const s = Math.sin(theta);
        const ca = Math.cos(angle);
        const sa = Math.sin(angle);
        return [
            ca * hatNormal[0] + sa * (c * hatAxisX[0] + s * hatAxisY[0]),
            ca * hatNormal[1] + sa * (c * hatAxisX[1] + s * hatAxisY[1]),
            ca * hatNormal[2] + sa * (c * hatAxisX[2] + s * hatAxisY[2])
        ];
    }

    // Screen position (face units) and depth of a ball-space direction at radius r.
    function hatProject(dir, r) {
        const m = orientation;
        const sx = dir[0] * r;
        const sy = dir[1] * r;
        const sz = dir[2] * r;
        return {
            x: 50 + m[0] * sx + m[1] * sy + m[2] * sz,
            y: 50 - (m[3] * sx + m[4] * sy + m[5] * sz),
            z: m[6] * sx + m[7] * sy + m[8] * sz
        };
    }

    readonly property var hatDark: [38, 22, 10]
    readonly property var hatMid: [126, 84, 48]

    function hatColor(shade) {
        const t = Math.max(0, Math.min(1, shade));
        const r = Math.round(hatDark[0] + (hatMid[0] - hatDark[0]) * t);
        const g = Math.round(hatDark[1] + (hatMid[1] - hatDark[1]) * t);
        const b = Math.round(hatDark[2] + (hatMid[2] - hatDark[2]) * t);
        return "rgb(" + r + "," + g + "," + b + ")";
    }

    // Rotates a ball-space vector by the current orientation.
    function rotateVec(v) {
        const m = orientation;
        return [
            m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
            m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
            m[6] * v[0] + m[7] * v[1] + m[8] * v[2]
        ];
    }

    // The whole ball squashes and travels; the features move with it.
    transform: [
        Scale {
            origin.x: face.width / 2
            origin.y: face.height
            xScale: face.squashX * (1 - face.breathe * 0.5)
            yScale: face.squashY * (1 + face.breathe) * face.talkSquash
        },
        Translate {
            x: face.travelX * face.diameter / 100
            y: face.travelY * face.diameter / 100
        }
    ]

    // ---------------------------------------------------------------------
    // Body — a clay ball lit from the upper left. The light is fixed, so the
    // surface shading stays put while the features roll and turn across it.
    // ---------------------------------------------------------------------
    Canvas {
        id: bodyCanvas
        anchors.fill: parent
        antialiasing: true
        opacity: face.asleep ? 0.68 : 1.0
        onPaint: {
            const ctx = getContext("2d");
            ctx.reset();
            ctx.clearRect(0, 0, width, height);

            const center = width / 2;
            const radius = Math.min(width, height) * 0.475;
            const light = ctx.createRadialGradient(
                width * 0.30, height * 0.24, radius * 0.04,
                center, center, radius * 1.12
            );
            light.addColorStop(0, Qt.tint(face.bodyColor, Qt.rgba(1, 1, 1, 0.62)));
            light.addColorStop(0.32, Qt.tint(face.bodyColor, Qt.rgba(1, 1, 1, 0.2)));
            light.addColorStop(0.72, face.bodyColor);
            light.addColorStop(0.82, Qt.darker(face.bodyColor, 1.18));
            light.addColorStop(1, "#000000");

            ctx.fillStyle = light;
            ctx.beginPath();
            ctx.arc(center, center, radius, 0, Math.PI * 2);
            ctx.fill();

            ctx.lineWidth = Math.max(1, width * 0.012);
            ctx.strokeStyle = colorRgba(Qt.lighter(face.bodyColor, 2.4), 0.68);
            ctx.stroke();

            ctx.lineWidth = Math.max(1, width * 0.009);
            ctx.strokeStyle = colorRgba(Qt.lighter(face.bodyColor, 5.0), 0.38);
            ctx.beginPath();
            ctx.arc(center, center, radius * 0.965, Math.PI * 1.05, Math.PI * 1.72);
            ctx.stroke();

            // Bounce light off the floor, on the lower right of the rim.
            ctx.lineWidth = Math.max(1, width * 0.02);
            ctx.strokeStyle = colorRgba(Qt.lighter(face.bodyColor, 9.0), 0.5);
            ctx.beginPath();
            ctx.arc(center, center, radius * 0.94, Math.PI * 0.08, Math.PI * 0.42, false);
            ctx.stroke();
        }
        function colorRgba(color, alpha) {
            return "rgba(" + Math.round(color.r * 255) + ","
                           + Math.round(color.g * 255) + ","
                           + Math.round(color.b * 255) + ","
                           + alpha + ")";
        }
        Behavior on opacity { NumberAnimation { duration: 700 } }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    function applyPose() {
        const closed = face.asleep ? 1.0 : (
            face.emotion === "enjoying" ? 1.0 :
            face.emotion === "sleepy" ? 0.78 : 0.0
        );
        const hearts = face.emotion === "love" ? 1.0 : 0.0;
        const dizzy = face.emotion === "dizzy";
        const wideEyes = face.emotion === "surprised"
                      || face.emotion === "listening"
                      || face.emotion === "excited";

        face.eyeHeight = face.emotion === "surprised" ? 24.0
                       : face.emotion === "excited" ? 23.0
                       : face.emotion === "sleepy" ? 12.0
                       : 20.0;
        face.eyeWidth = face.emotion === "excited" ? 15.0 : (wideEyes ? 14.0 : 12.8);
        face.eyeTilt = face.emotion === "sad" ? 0.22 : 0.0;
        face.closedAmount = closed;
        face.heartAmount = hearts;
        face.dizzyAmount = dizzy ? 1.0 : 0.0;
        // The reference uses solid OLED eye shapes rather than visible pupils.
        face.pupilAmount = 0.0;
        face.browSadAmount = face.emotion === "sad" ? 1.0 : 0.0;
        face.smileAmount = [ "happy", "enjoying", "excited", "love" ].includes(face.emotion)
                         ? 1.0 : 0.0;
        face.frownAmount = face.emotion === "sad" ? 1.0 : 0.0;
        face.mouthFillAmount = 0.0;
        face.surpriseAmount = face.emotion === "surprised" ? 1.0 : 0.0;
        face.thinkingMouthAmount = face.emotion === "thinking" ? 1.0 : 0.0;
        face.listeningMouthAmount = face.emotion === "listening" ? 1.0 : 0.0;
        face.blushAmount = 0.0;
        face.sparkleAmount = 0.0;
        face.ringAmount = 0.0;
        face.speechRingAmount = 0.0;
    }

    function transitionPose() {
        applyPose();
        reactionAnimation.restart();
        canvas.requestPaint();
    }

    ParallelAnimation {
        id: reactionAnimation
        NumberAnimation {
            target: face
            property: "reaction"
            to: 1
            duration: 120
            easing.type: Easing.OutQuad
        }
        SequentialAnimation {
            PauseAnimation { duration: 120 }
            NumberAnimation {
                target: face
                property: "reaction"
                to: 0
                duration: 420
                easing.type: Easing.OutElastic
            }
        }
    }

    // ---------------------------------------------------------------------
    // Moves. Each one is a self-contained sequence, named after the Grok Bots
    // Studio animations. Playing a move stops whatever else is moving the ball.
    // ---------------------------------------------------------------------
    function resetMoves() {
        face.hopY = 0;
        face.rollX = 0;
        face.shiverX = 0;
        face.orbitAmount = 0;
        face.squashX = 1;
        face.squashY = 1;
        face.spin = 0;
        face.wobbleRoll = 0;
        face.moveSway = 0;
        face.thoughtAmount = 0;
        face.wideAmount = 0;
        face.winkAmount = 0;
        face.exclaimAmount = 0;
        face.sleepMove = 0;
        face.ringPhase = 0;
        face.burstPhase = 0;
        face.swirlAmount = 0;
        face.trailAmount = 0;
    }

    function play(name) {
        const moves = {
            "idle": idleAnimation,
            "thinking": thinkingAnimation,
            "wink": winkAnimation,
            "wide": wideAnimation,
            "alert": alertAnimation,
            "notification": notificationAnimation,
            "exclamation": exclamationAnimation,
            "sleep": sleepAnimation,
            "egg": eggAnimation,
            "hexagon": hexagonAnimation,
            "play": playAnimation,
            "orbit": orbitAnimation,
            "swirl": swirlAnimation,
            "burst": burstAnimation,
            "comet": cometAnimation,
            "bounce": bounceAnimation
        };
        const move = moves[name];
        if (!move) {
            return;
        }
        for (const key in moves) {
            moves[key].stop();
        }
        face.resetMoves();
        move.restart();
    }

    // Gentle float with a blink.
    SequentialAnimation {
        id: idleAnimation
        loops: 2
        NumberAnimation { target: face; property: "hopY"; to: -3; duration: 1100; easing.type: Easing.InOutSine }
        NumberAnimation { target: face; property: "hopY"; to: 0; duration: 1100; easing.type: Easing.InOutSine }
        ScriptAction { script: blinkAnimation.restart() }
    }

    // Looks up and sways while a few thought dots appear.
    SequentialAnimation {
        id: thinkingAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "thoughtAmount"; to: 1; duration: 300; easing.type: Easing.InOutCubic }
            NumberAnimation { target: face; property: "moveSway"; to: 1; duration: 300; easing.type: Easing.InOutCubic }
        }
        PauseAnimation { duration: 1500 }
        ParallelAnimation {
            NumberAnimation { target: face; property: "thoughtAmount"; to: 0; duration: 300; easing.type: Easing.InOutCubic }
            NumberAnimation { target: face; property: "moveSway"; to: 0; duration: 500; easing.type: Easing.InOutCubic }
        }
    }

    // One eye closes and the ball tilts with it.
    ParallelAnimation {
        id: winkAnimation
        SequentialAnimation {
            NumberAnimation { target: face; property: "winkAmount"; to: 1; duration: 90; easing.type: Easing.InQuad }
            PauseAnimation { duration: 320 }
            NumberAnimation { target: face; property: "winkAmount"; to: 0; duration: 130; easing.type: Easing.OutQuad }
        }
        SequentialAnimation {
            NumberAnimation { target: face; property: "wobbleRoll"; to: -7; duration: 250; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "wobbleRoll"; to: 0; duration: 300; easing.type: Easing.OutQuad }
        }
    }

    // Eyes open wide and hold.
    SequentialAnimation {
        id: wideAnimation
        NumberAnimation { target: face; property: "wideAmount"; to: 1; duration: 200; easing.type: Easing.OutBack }
        PauseAnimation { duration: 700 }
        NumberAnimation { target: face; property: "wideAmount"; to: 0; duration: 320; easing.type: Easing.InOutCubic }
    }

    // Wide eyes, a quick stretch upward and a startled tremble.
    ParallelAnimation {
        id: alertAnimation
        SequentialAnimation {
            NumberAnimation { target: face; property: "wideAmount"; to: 1; duration: 120; easing.type: Easing.OutQuad }
            PauseAnimation { duration: 600 }
            NumberAnimation { target: face; property: "wideAmount"; to: 0; duration: 300; easing.type: Easing.InOutCubic }
        }
        SequentialAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 1.06; duration: 100; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 350; easing.type: Easing.OutElastic }
        }
        SequentialAnimation {
            loops: 2
            NumberAnimation { target: face; property: "shiverX"; to: 2; duration: 45 }
            NumberAnimation { target: face; property: "shiverX"; to: -2; duration: 90 }
            NumberAnimation { target: face; property: "shiverX"; to: 0; duration: 45 }
        }
    }

    // A ring ripples out from the ball while it bounces twice.
    ParallelAnimation {
        id: notificationAnimation
        NumberAnimation { target: face; property: "ringPhase"; from: 0; to: 1; duration: 700; easing.type: Easing.OutQuad }
        SequentialAnimation {
            NumberAnimation { target: face; property: "hopY"; to: -6; duration: 130; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "hopY"; to: 0; duration: 130; easing.type: Easing.InQuad }
            NumberAnimation { target: face; property: "hopY"; to: -6; duration: 130; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "hopY"; to: 0; duration: 130; easing.type: Easing.InQuad }
        }
    }

    // Surprise: a hop with an open mouth and wide eyes.
    ParallelAnimation {
        id: exclamationAnimation
        SequentialAnimation {
            NumberAnimation { target: face; property: "exclaimAmount"; to: 1; duration: 110; easing.type: Easing.OutQuad }
            PauseAnimation { duration: 450 }
            NumberAnimation { target: face; property: "exclaimAmount"; to: 0; duration: 260; easing.type: Easing.InQuad }
        }
        SequentialAnimation {
            NumberAnimation { target: face; property: "hopY"; to: -10; duration: 160; easing.type: Easing.OutCubic }
            ParallelAnimation {
                NumberAnimation { target: face; property: "hopY"; to: 0; duration: 220; easing.type: Easing.InQuad }
                NumberAnimation { target: face; property: "squashY"; to: 0.86; duration: 220; easing.type: Easing.InQuad }
            }
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 300; easing.type: Easing.OutElastic }
        }
    }

    // The ball droops and the eyes close, with the sleepy "z"s.
    SequentialAnimation {
        id: sleepAnimation
        NumberAnimation { target: face; property: "sleepMove"; to: 1; duration: 600; easing.type: Easing.InOutCubic }
        PauseAnimation { duration: 1800 }
        NumberAnimation { target: face; property: "sleepMove"; to: 0; duration: 500; easing.type: Easing.InOutCubic }
    }

    // Stretches into an egg, holds, then wobbles back.
    SequentialAnimation {
        id: eggAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 1.14; duration: 350; easing.type: Easing.InOutSine }
            NumberAnimation { target: face; property: "squashX"; to: 0.9; duration: 350; easing.type: Easing.InOutSine }
        }
        PauseAnimation { duration: 500 }
        ParallelAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 400; easing.type: Easing.OutElastic }
            NumberAnimation { target: face; property: "squashX"; to: 1; duration: 400; easing.type: Easing.OutElastic }
        }
    }

    // Turns in six steps of 60 degrees, like a hexagon's facets.
    SequentialAnimation {
        id: hexagonAnimation
        NumberAnimation { target: face; property: "spin"; to: 60; duration: 200; easing.type: Easing.OutQuad }
        PauseAnimation { duration: 120 }
        NumberAnimation { target: face; property: "spin"; to: 120; duration: 200; easing.type: Easing.OutQuad }
        PauseAnimation { duration: 120 }
        NumberAnimation { target: face; property: "spin"; to: 180; duration: 200; easing.type: Easing.OutQuad }
        PauseAnimation { duration: 120 }
        NumberAnimation { target: face; property: "spin"; to: 240; duration: 200; easing.type: Easing.OutQuad }
        PauseAnimation { duration: 120 }
        NumberAnimation { target: face; property: "spin"; to: 300; duration: 200; easing.type: Easing.OutQuad }
        PauseAnimation { duration: 120 }
        NumberAnimation { target: face; property: "spin"; to: 360; duration: 200; easing.type: Easing.OutQuad }
    }

    // Playful: rolls one way, hops, rolls back and settles with an elastic squash.
    SequentialAnimation {
        id: playAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "rollX"; to: -8; duration: 260; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "hopY"; to: -7; duration: 260; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "squashY"; to: 0.94; duration: 260; easing.type: Easing.OutQuad }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "rollX"; to: 8; duration: 380; easing.type: Easing.InOutSine }
            NumberAnimation { target: face; property: "hopY"; to: 0; duration: 380; easing.type: Easing.InQuad }
            NumberAnimation { target: face; property: "squashY"; to: 1.04; duration: 380; easing.type: Easing.InOutSine }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "rollX"; to: 0; duration: 320; easing.type: Easing.InOutSine }
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 320; easing.type: Easing.OutElastic }
        }
    }

    // The ball travels a small loop while it spins.
    SequentialAnimation {
        id: orbitAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "orbitPhase"; from: 0; to: 1; duration: 1400; easing.type: Easing.Linear }
            NumberAnimation { target: face; property: "spin"; from: 0; to: 360; duration: 1400; easing.type: Easing.InOutSine }
            SequentialAnimation {
                NumberAnimation { target: face; property: "orbitAmount"; from: 0; to: 1; duration: 200 }
                PauseAnimation { duration: 1000 }
                NumberAnimation { target: face; property: "orbitAmount"; from: 1; to: 0; duration: 200 }
            }
        }
    }

    // The ball spins while small dots circle it.
    ParallelAnimation {
        id: swirlAnimation
        NumberAnimation { target: face; property: "spin"; from: 0; to: 360; duration: 1400; easing.type: Easing.InOutSine }
        NumberAnimation { target: face; property: "swirlPhase"; from: 0; to: 1; duration: 1400; easing.type: Easing.Linear }
        SequentialAnimation {
            NumberAnimation { target: face; property: "swirlAmount"; to: 1; duration: 200 }
            PauseAnimation { duration: 1000 }
            NumberAnimation { target: face; property: "swirlAmount"; to: 0; duration: 200 }
        }
    }

    // The ball pops out, flashes wide eyes and throws dots outward.
    ParallelAnimation {
        id: burstAnimation
        NumberAnimation { target: face; property: "burstPhase"; from: 0; to: 1; duration: 650; easing.type: Easing.OutCubic }
        SequentialAnimation {
            ParallelAnimation {
                NumberAnimation { target: face; property: "squashX"; to: 0.86; duration: 110; easing.type: Easing.OutQuad }
                NumberAnimation { target: face; property: "squashY"; to: 0.86; duration: 110; easing.type: Easing.OutQuad }
            }
            ParallelAnimation {
                NumberAnimation { target: face; property: "squashX"; to: 1.14; duration: 220; easing.type: Easing.OutBack }
                NumberAnimation { target: face; property: "squashY"; to: 1.14; duration: 220; easing.type: Easing.OutBack }
            }
            ParallelAnimation {
                NumberAnimation { target: face; property: "squashX"; to: 1; duration: 400; easing.type: Easing.OutElastic }
                NumberAnimation { target: face; property: "squashY"; to: 1; duration: 400; easing.type: Easing.OutElastic }
            }
        }
        SequentialAnimation {
            NumberAnimation { target: face; property: "wideAmount"; to: 1; duration: 100 }
            PauseAnimation { duration: 400 }
            NumberAnimation { target: face; property: "wideAmount"; to: 0; duration: 300 }
        }
    }

    // The ball dashes to one side, stretched, with a trail, then glides back.
    SequentialAnimation {
        id: cometAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "rollX"; to: 12; duration: 260; easing.type: Easing.OutCubic }
            NumberAnimation { target: face; property: "squashX"; to: 1.14; duration: 260; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "squashY"; to: 0.9; duration: 260; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "trailAmount"; to: 1; duration: 120 }
        }
        PauseAnimation { duration: 180 }
        ParallelAnimation {
            NumberAnimation { target: face; property: "trailAmount"; to: 0; duration: 400 }
            NumberAnimation { target: face; property: "squashX"; to: 1; duration: 400; easing.type: Easing.OutElastic }
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 400; easing.type: Easing.OutElastic }
        }
        NumberAnimation { target: face; property: "rollX"; to: 0; duration: 900; easing.type: Easing.InOutSine }
    }

    // Wobble and bounce, used when petting.
    SequentialAnimation {
        id: bounceAnimation
        ParallelAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 0.84; duration: 120; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "squashX"; to: 1.12; duration: 120; easing.type: Easing.OutQuad }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "hopY"; to: -10; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: face; property: "squashY"; to: 1.08; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: face; property: "squashX"; to: 0.94; duration: 300; easing.type: Easing.OutCubic }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "hopY"; to: 0; duration: 320; easing.type: Easing.InQuad }
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 320; easing.type: Easing.InQuad }
            NumberAnimation { target: face; property: "squashX"; to: 1; duration: 320; easing.type: Easing.InQuad }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 0.78; duration: 100; easing.type: Easing.OutQuad }
            NumberAnimation { target: face; property: "squashX"; to: 1.16; duration: 100; easing.type: Easing.OutQuad }
        }
        ParallelAnimation {
            NumberAnimation { target: face; property: "squashY"; to: 1; duration: 500; easing.type: Easing.OutElastic }
            NumberAnimation { target: face; property: "squashX"; to: 1; duration: 500; easing.type: Easing.OutElastic }
        }
    }

    // ---------------------------------------------------------------------
    // Particles. This canvas reaches past the face, so dots and rings thrown
    // outside the ball are not clipped.
    // ---------------------------------------------------------------------
    Canvas {
        id: particleCanvas
        x: -face.width * 0.3
        y: -face.height * 0.3
        width: face.width * 1.6
        height: face.height * 1.6
        antialiasing: true
        onPaint: {
            const ctx = getContext("2d");
            ctx.reset();
            ctx.clearRect(0, 0, width, height);

            const unit = face.diameter / 100;
            const ox = (width - 100 * unit) / 2;
            const oy = (height - 100 * unit) / 2;
            ctx.setTransform(unit, 0, 0, unit, ox, oy);
            ctx.fillStyle = face.faceColor;
            ctx.strokeStyle = face.faceColor;

            drawHat(ctx);

            const thought = Math.max(face.thinkingMouthAmount, face.thoughtAmount);
            if (thought > 0.01) {
                const dots = [[86, 14, 1.3], [92, 8, 1.8]];
                for (let i = 0; i < dots.length; i++) {
                    const wave = 0.5 + 0.5 * Math.sin((face.idlePhase + i * 0.2) * Math.PI * 2);
                    ctx.globalAlpha = thought * (0.35 + 0.6 * wave);
                    circle(ctx, dots[i][0], dots[i][1], dots[i][2]);
                }
            }

            if (face.ringPhase > 0.001 && face.ringPhase < 0.999) {
                ctx.globalAlpha = (1 - face.ringPhase) * 0.8;
                ctx.lineWidth = 1.3;
                ctx.beginPath();
                ctx.arc(50, 50, face.ballRadius + 2 + face.ringPhase * 12, 0, Math.PI * 2);
                ctx.stroke();
            }

            if (face.swirlAmount > 0.01) {
                for (let i = 0; i < 6; i++) {
                    const angle = (face.swirlPhase + i / 6) * Math.PI * 2;
                    const front = 0.5 + 0.5 * Math.sin(angle);
                    const x = 50 + Math.cos(angle) * 56;
                    const y = 50 + Math.sin(angle) * 14;
                    ctx.globalAlpha = face.swirlAmount * (0.3 + 0.7 * front);
                    circle(ctx, x, y, 2.2);
                }
            }

            if (face.burstPhase > 0.001 && face.burstPhase < 0.999) {
                for (let i = 0; i < 8; i++) {
                    const angle = i * Math.PI / 4;
                    const distance = face.ballRadius + 2 + face.burstPhase * 16;
                    ctx.globalAlpha = (1 - face.burstPhase) * 0.9;
                    circle(ctx, 50 + Math.cos(angle) * distance, 50 + Math.sin(angle) * distance, 2.2);
                }
            }

            if (face.trailAmount > 0.01) {
                for (let k = 1; k <= 4; k++) {
                    ctx.globalAlpha = face.trailAmount * (1 - k / 5) * 0.8;
                    circle(ctx, 50 - face.ballRadius - 2 - k * 7, 50, 2.6 * (1 - k / 5) + 0.6);
                }
            }

            ctx.globalAlpha = 1;
        }

        function circle(ctx, x, y, r) {
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
        }

        function visibility(z) {
            return Math.max(0, Math.min(1, (z - 0.12) / 0.3));
        }

        function fillPolygon(ctx, points, fill) {
            ctx.beginPath();
            ctx.moveTo(points[0].x, points[0].y);
            for (let i = 1; i < points.length; i++) {
                ctx.lineTo(points[i].x, points[i].y);
            }
            ctx.closePath();
            ctx.fillStyle = fill;
            ctx.fill();
            ctx.strokeStyle = fill;
            ctx.lineWidth = 0.8;
            ctx.stroke();
        }

        // Builds the hat as shaded quads with their depth. Each quad is lit by
        // its normal in ball space rotated with the ball.
        function hatQuads() {
            const alpha = 42 * Math.PI / 180;
            const beta = 24 * Math.PI / 180;
            const segs = 40;
            const quads = [];
            const lightLen = Math.sqrt(hatLight[0] * hatLight[0] + hatLight[1] * hatLight[1] + hatLight[2] * hatLight[2]);

            const shadeFor = (dir) => {
                const n = face.rotateVec(dir);
                const d = (n[0] * hatLight[0] + n[1] * hatLight[1] + n[2] * hatLight[2]) / lightLen;
                return 0.3 + 0.6 * Math.max(0, d);
            };
            const brimPoint = (t, outer) => {
                const lift = outer ? 1.5 + 4 * Math.cos(t) * Math.cos(t) : 2;
                return face.hatProject(face.hatDirection(t, outer ? alpha : beta), face.ballRadius + lift);
            };
            const crownPoint = (t, k, rings) => {
                const u = k / rings;
                const ang = beta * (1 - 0.22 * u);
                return face.hatProject(face.hatDirection(t, ang), face.ballRadius + 2 + 13 * u);
            };

            for (let i = 0; i < segs; i++) {
                const t0 = i / segs * Math.PI * 2;
                const t1 = (i + 1) / segs * Math.PI * 2;
                const tm = (t0 + t1) / 2;
                const pts = [brimPoint(t0, true), brimPoint(t1, true), brimPoint(t1, false), brimPoint(t0, false)];
                quads.push({ pts: pts, z: (pts[0].z + pts[1].z + pts[2].z + pts[3].z) / 4,
                             shade: shadeFor(face.hatDirection(tm, (alpha + beta) / 2)), brim: true });
            }

            const rings = 6;
            for (let k = 0; k < rings; k++) {
                for (let i = 0; i < segs; i++) {
                    const t0 = i / segs * Math.PI * 2;
                    const t1 = (i + 1) / segs * Math.PI * 2;
                    const tm = (t0 + t1) / 2;
                    const pts = [crownPoint(t0, k, rings), crownPoint(t1, k, rings),
                                 crownPoint(t1, k + 1, rings), crownPoint(t0, k + 1, rings)];
                    const ang = beta * (1 - 0.22 * (k + 0.5) / rings);
                    quads.push({ pts: pts, z: (pts[0].z + pts[1].z + pts[2].z + pts[3].z) / 4,
                                 shade: shadeFor(face.hatDirection(tm, ang)), brim: false, band: k === 2 });
                }
            }

            const top = [];
            for (let i = 0; i < segs; i++) {
                top.push(crownPoint(i / segs * Math.PI * 2, rings, rings));
            }
            quads.push({ pts: top, z: top.reduce((sum, p) => sum + p.z, 0) / top.length,
                         shade: shadeFor(face.hatNormal), brim: false });
            return quads;
        }

        // Draws the whole hat, back to front, over the ball. The hat sits above
        // the head, so its far side only shows where it is not hidden by
        // the rest of the hat.
        function drawHat(ctx) {
            const quads = hatQuads();
            quads.sort((a, b) => a.z - b.z);
            ctx.save();
            ctx.lineJoin = "round";
            for (const q of quads) {
                fillPolygon(ctx, q.pts, face.hatColor(q.band ? 0.22 + 0.3 * q.shade : q.shade));
            }
            ctx.restore();
        }
    }

    // ---------------------------------------------------------------------
    // Features
    // ---------------------------------------------------------------------
    Canvas {
        id: canvas
        anchors.fill: parent
        antialiasing: true
        renderStrategy: Canvas.Immediate
        transform: Scale {
            origin.x: face.width / 2
            origin.y: face.height / 2
            xScale: 1 + face.reaction * 0.018
            yScale: 1 + face.reaction * 0.018
        }

        onPaint: {
            const ctx = getContext("2d");
            ctx.reset();
            ctx.clearRect(0, 0, width, height);

            ctx.fillStyle = face.faceColor;
            ctx.strokeStyle = face.faceColor;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";

            drawEyes(ctx);
            drawMouth(ctx);
        }

        function roundRect(ctx, x, y, w, h, r) {
            r = Math.max(0, Math.min(r, w / 2, h / 2));
            ctx.beginPath();
            ctx.moveTo(x + r, y);
            ctx.arcTo(x + w, y, x + w, y + h, r);
            ctx.arcTo(x + w, y + h, x, y + h, r);
            ctx.arcTo(x, y + h, x, y, r);
            ctx.arcTo(x, y, x + w, y, r);
            ctx.closePath();
        }

        function circle(ctx, x, y, r) {
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
        }

        function heart(ctx, x, y, size) {
            ctx.beginPath();
            ctx.moveTo(x, y + size * 0.45);
            ctx.bezierCurveTo(x - size * 1.2, y - size * 0.25,
                              x - size * 0.55, y - size * 1.1, x, y - size * 0.45);
            ctx.bezierCurveTo(x + size * 0.55, y - size * 1.1,
                              x + size * 1.2, y - size * 0.25, x, y + size * 0.45);
            ctx.closePath();
            ctx.fill();
        }

        function spiral(ctx, x, y, radius) {
            ctx.beginPath();
            const turns = 2.25;
            const steps = 32;
            for (let i = 0; i <= steps; i++) {
                const progress = i / steps;
                const angle = progress * Math.PI * 2 * turns;
                const distance = radius * (1 - progress * 0.84);
                const px = x + Math.cos(angle) * distance;
                const py = y + Math.sin(angle) * distance;
                if (i === 0) {
                    ctx.moveTo(px, py);
                } else {
                    ctx.lineTo(px, py);
                }
            }
            ctx.stroke();
        }

        function sparkle(ctx, x, y, r) {
            ctx.beginPath();
            ctx.moveTo(x, y - r);
            ctx.quadraticCurveTo(x, y, x + r, y);
            ctx.quadraticCurveTo(x, y, x, y + r);
            ctx.quadraticCurveTo(x, y, x - r, y);
            ctx.quadraticCurveTo(x, y, x, y - r);
            ctx.closePath();
            ctx.fill();
        }

        function rgba(color, alpha) {
            return "rgba(" + Math.round(color.r * 255) + ","
                           + Math.round(color.g * 255) + ","
                           + Math.round(color.b * 255) + ","
                           + alpha + ")";
        }

        // Points the canvas at face-plane point (x, y) on the turned ball. Shapes
        // drawn afterwards use face-plane coordinates, linearised around that
        // point so they bend with the surface. Returns the point's depth.
        function bindFeature(ctx, x, y) {
            const unit = Math.min(width, height) / 100;
            const ox = (width - 100 * unit) / 2;
            const oy = (height - 100 * unit) / 2;
            const step = 0.25;
            const c = face.sphereAt(x, y);
            const dx = face.sphereAt(x + step, y);
            const dy = face.sphereAt(x, y + step);
            const m11 = (dx.x - c.x) / step;
            const m21 = (dx.y - c.y) / step;
            const m12 = (dy.x - c.x) / step;
            const m22 = (dy.y - c.y) / step;
            ctx.setTransform(unit * m11, unit * m21, unit * m12, unit * m22,
                             ox + unit * (c.x - m11 * x - m12 * y),
                             oy + unit * (c.y - m21 * x - m22 * y));
            return c.z;
        }

        // Features fade out as they turn past the rim.
        function visibility(z) {
            return Math.max(0, Math.min(1, (z - 0.12) / 0.3));
        }

        function drawEyes(ctx) {
            const eyeY = 42 + face.gazeY * 1.2
                       + Math.sin(face.idlePhase * Math.PI * 2) * 0.35;
            const shift = face.gazeX * 1.5;
            const rx = (face.eyeWidth + face.wideAmount * 1.5) / 2;

            if (face.browSadAmount > 0.01) {
                ctx.save();
                ctx.lineWidth = 1.6;
                ctx.globalAlpha = face.browSadAmount * 0.78
                                * visibility(bindFeature(ctx, 32 + shift, 30));
                ctx.beginPath();
                ctx.moveTo(26.5 + shift, 32.0);
                ctx.lineTo(38.0 + shift, 28.6);
                ctx.stroke();
                ctx.globalAlpha = face.browSadAmount * 0.78
                                * visibility(bindFeature(ctx, 68 + shift, 30));
                ctx.beginPath();
                ctx.moveTo(73.5 + shift, 32.0);
                ctx.lineTo(62.0 + shift, 28.6);
                ctx.stroke();
                ctx.restore();
            }

            const eyes = [
                { x: 34 + shift, tilt: face.eyeTilt, wink: 0 },
                { x: 66 + shift, tilt: -face.eyeTilt, wink: face.winkAmount }
            ];

            for (let i = 0; i < eyes.length; i++) {
                const eye = eyes[i];
                const vis = visibility(bindFeature(ctx, eye.x, eyeY));
                if (vis <= 0.01) {
                    continue;
                }

                const closed = Math.max(face.closedAmount, face.blink, face.sleepMove, eye.wink);
                const normalAlpha = (1 - face.heartAmount)
                                  * (1 - face.dizzyAmount)
                                  * (1 - closed);
                const closedAlpha = (1 - face.heartAmount) * closed;
                const h = Math.max(1.2, (face.eyeHeight + face.wideAmount * 4) * (1 - closed * 0.92));

                // The main oval eye smoothly shrinks into the eyelid.
                ctx.save();
                ctx.globalAlpha = normalAlpha * vis;
                ctx.translate(eye.x, eyeY);
                ctx.rotate(eye.tilt);
                roundRect(ctx, -rx, -h / 2, rx * 2, h, rx);
                ctx.fill();
                ctx.restore();

                // Closed lids remain visible during the morph, like the OLED
                // face's squint and blink frames.
                if (closedAlpha > 0.01) {
                    ctx.save();
                    ctx.globalAlpha = closedAlpha * vis;
                    // Sleeping lids curve down; happy, wink and blink lids curve up.
                    const lidDown = face.sleepShown;
                    ctx.lineWidth = 2.8;
                    ctx.beginPath();
                    ctx.arc(eye.x, eyeY + 1, 7.2,
                            lidDown ? 0 : Math.PI, lidDown ? Math.PI : Math.PI * 2, false);
                    ctx.stroke();
                    ctx.restore();
                }

                if (face.heartAmount > 0.01) {
                    ctx.save();
                    ctx.globalAlpha = face.heartAmount * vis;
                    ctx.fillStyle = face.emotion === "love" ? face.accentColor : face.faceColor;
                    heart(ctx, eye.x, eyeY, 8.5);
                    ctx.restore();
                }

                if (face.dizzyAmount > 0.01) {
                    ctx.save();
                    ctx.globalAlpha = face.dizzyAmount * vis;
                    ctx.lineWidth = 2.2;
                    spiral(ctx, eye.x, eyeY, 8.5);
                    ctx.restore();
                }

                if (face.pupilAmount > 0.01) {
                    ctx.save();
                    ctx.globalAlpha = face.pupilAmount * normalAlpha * vis;
                    ctx.fillStyle = face.screenColor;
                    circle(ctx, eye.x + face.gazeX * 1.6, eyeY - 1.2 + face.gazeY * 1.2, 2.5);
                    ctx.restore();
                }
            }
        }

        function drawMouth(ctx) {
            const vis = visibility(bindFeature(ctx, 50, 63));
            if (vis <= 0.01) {
                return;
            }

            ctx.fillStyle = face.faceColor;
            ctx.lineWidth = 2.3;

            if (face.talking) {
                const radius = 6.2;
                const height = 2.0 + face.mouthOpen * 6.2;
                ctx.save();
                ctx.globalAlpha = vis;
                ctx.translate(50, 64);
                ctx.scale(1, height / radius);
                ctx.beginPath();
                ctx.arc(0, 0, radius, 0, Math.PI * 2);
                ctx.fill();
                ctx.restore();
                return;
            }

            const surprise = Math.max(face.surpriseAmount, face.exclaimAmount);
            const special = Math.max(
                surprise,
                face.thinkingMouthAmount,
                face.listeningMouthAmount
            );
            const neutralAlpha = Math.max(
                0,
                1 - face.smileAmount - face.frownAmount - special
            );

            if (neutralAlpha > 0.01) {
                ctx.save();
                ctx.globalAlpha = neutralAlpha * vis;
                roundRect(ctx, 46, 63.4, 8.0, 2.2, 1.1);
                ctx.fill();
                ctx.restore();
            }

            if (face.smileAmount > 0.01) {
                ctx.save();
                ctx.globalAlpha = face.smileAmount * (1 - face.mouthFillAmount) * vis;
                ctx.beginPath();
                ctx.arc(50, 60, 7.0, Math.PI * 0.15, Math.PI * 0.85, false);
                ctx.stroke();
                ctx.restore();

                ctx.save();
                ctx.globalAlpha = face.smileAmount * face.mouthFillAmount * vis;
                ctx.beginPath();
                ctx.moveTo(43, 61);
                ctx.quadraticCurveTo(50, 71.5, 57, 61);
                ctx.quadraticCurveTo(50, 65.5, 43, 61);
                ctx.closePath();
                ctx.fill();
                ctx.restore();
            }

            if (face.frownAmount > 0.01) {
                ctx.save();
                ctx.globalAlpha = face.frownAmount * vis;
                ctx.beginPath();
                ctx.arc(50, 69, 5.5, Math.PI, Math.PI * 2, false);
                ctx.stroke();
                ctx.restore();
            }

            if (surprise > 0.01) {
                ctx.save();
                ctx.globalAlpha = surprise * vis;
                ctx.lineWidth = 2.2;
                ctx.beginPath();
                ctx.ellipse(50, 64.5, 3.0, 4.0, 0, 0, Math.PI * 2);
                ctx.stroke();
                ctx.restore();
            }

            if (face.thinkingMouthAmount > 0.01) {
                ctx.save();
                ctx.globalAlpha = face.thinkingMouthAmount * vis;
                ctx.beginPath();
                ctx.moveTo(44, 64);
                ctx.bezierCurveTo(47, 60.5, 48.5, 67, 51, 63.5);
                ctx.bezierCurveTo(53.5, 60, 55, 66.5, 57, 63.5);
                ctx.stroke();
                ctx.restore();
            }

            if (face.listeningMouthAmount > 0.01) {
                ctx.save();
                ctx.globalAlpha = face.listeningMouthAmount * vis;
                roundRect(ctx, 46.6, 63.6, 6.8, 2.0, 1.0);
                ctx.fill();
                ctx.restore();
            }
        }

        function drawBlush(ctx) {
            if (face.blushAmount <= 0.01) {
                return;
            }
            const blush = face.accentColor;
            const radius = 8.0;
            const spots = [29, 71];
            ctx.save();
            ctx.globalCompositeOperation = "lighter";
            ctx.globalAlpha = face.blushAmount;
            for (let i = 0; i < spots.length; i++) {
                const x = spots[i] + face.gazeX * 1.2;
                const y = 55.5;
                const gradient = ctx.createRadialGradient(x, y, 0, x, y, radius);
                gradient.addColorStop(0, rgba(blush, 0.95));
                gradient.addColorStop(0.55, rgba(blush, 0.36));
                gradient.addColorStop(1, rgba(blush, 0));
                ctx.fillStyle = gradient;
                circle(ctx, x, y, radius);
            }
            ctx.restore();
        }

        function drawSparkles(ctx) {
            if (face.sparkleAmount <= 0.01) {
                return;
            }
            const spots = [
                [20, 24, 3.6], [80, 20, 4.2], [16, 73, 2.9],
                [83, 76, 3.8], [50, 13, 2.4], [33, 12, 1.8], [68, 88, 2.2]
            ];
            ctx.save();
            ctx.globalCompositeOperation = "lighter";
            ctx.fillStyle = Qt.lighter(face.faceColor, 1.35);
            for (let i = 0; i < spots.length; i++) {
                const phase = (face.pulse + i * 0.19) % 1;
                const wave = 0.5 + 0.5 * Math.sin(phase * Math.PI * 2);
                ctx.globalAlpha = face.sparkleAmount * (0.18 + 0.78 * wave);
                sparkle(ctx, spots[i][0], spots[i][1], spots[i][2] * (0.75 + 0.4 * wave));
            }
            ctx.restore();
        }
    }

    Behavior on eyeHeight { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on eyeWidth { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on eyeTilt { NumberAnimation { duration: 280; easing.type: Easing.InOutCubic } }
    Behavior on closedAmount { NumberAnimation { duration: 230; easing.type: Easing.InOutCubic } }
    Behavior on heartAmount { NumberAnimation { duration: 300; easing.type: Easing.InOutBack } }
    Behavior on dizzyAmount { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on pupilAmount { NumberAnimation { duration: 180; easing.type: Easing.InOutCubic } }
    Behavior on browSadAmount { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on smileAmount { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on frownAmount { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on mouthFillAmount { NumberAnimation { duration: 240; easing.type: Easing.InOutCubic } }
    Behavior on surpriseAmount { NumberAnimation { duration: 180; easing.type: Easing.OutBack } }
    Behavior on thinkingMouthAmount { NumberAnimation { duration: 220; easing.type: Easing.InOutCubic } }
    Behavior on listeningMouthAmount { NumberAnimation { duration: 220; easing.type: Easing.InOutCubic } }
    Behavior on blushAmount { NumberAnimation { duration: 320; easing.type: Easing.InOutCubic } }
    Behavior on sparkleAmount { NumberAnimation { duration: 220; easing.type: Easing.InOutCubic } }
    Behavior on ringAmount { NumberAnimation { duration: 260; easing.type: Easing.InOutCubic } }
    Behavior on speechRingAmount { NumberAnimation { duration: 180; easing.type: Easing.InOutCubic } }
    Behavior on droop { NumberAnimation { duration: 400; easing.type: Easing.InOutCubic } }

    // ---------------------------------------------------------------------
    // Sleepy "z"s
    // ---------------------------------------------------------------------
    Repeater {
        model: 3
        delegate: Text {
            required property int index
            text: "z"
            color: face.faceColor
            font.pixelSize: Math.max(8, face.diameter * (0.075 + index * 0.028))
            font.bold: true
            x: face.width / 2 + face.diameter * (0.22 + index * 0.085)
            y: face.height / 2 - face.diameter * (0.30 + index * 0.07)
            visible: face.sleepShown
            opacity: 0
            scale: 0.8

            SequentialAnimation on opacity {
                running: face.sleepShown
                loops: Animation.Infinite
                PauseAnimation { duration: index * 600 }
                NumberAnimation { from: 0; to: 0.9; duration: 900; easing.type: Easing.OutQuad }
                NumberAnimation { from: 0.9; to: 0; duration: 1400; easing.type: Easing.InQuad }
                PauseAnimation { duration: 500 }
            }
            SequentialAnimation on scale {
                running: face.sleepShown
                loops: Animation.Infinite
                NumberAnimation { from: 0.8; to: 1.15; duration: 2300; easing.type: Easing.InOutSine }
                NumberAnimation { from: 1.15; to: 0.8; duration: 2300; easing.type: Easing.InOutSine }
            }
        }
    }

    // ---------------------------------------------------------------------
    // Idle life
    // ---------------------------------------------------------------------
    Timer {
        id: blinkTimer
        interval: 2600 + Math.random() * 3600
        repeat: true
        running: !face.asleep
        onTriggered: {
            blinkAnimation.restart();
            interval = 2600 + Math.random() * 3600;
        }
    }

    SequentialAnimation {
        id: blinkAnimation
        NumberAnimation { target: face; property: "blink"; to: 1; duration: 85; easing.type: Easing.InQuad }
        NumberAnimation { target: face; property: "blink"; to: 0; duration: 110; easing.type: Easing.OutQuad }
    }

    Timer {
        id: gazeTimer
        interval: 2400 + Math.random() * 3200
        repeat: true
        running: !face.gazeLocked
              && !face.hovered
              && !face.asleep
              && !face.listening
              && !face.thinking
        onTriggered: {
            face.gazeX = (Math.random() * 2 - 1) * 0.75;
            face.gazeY = (Math.random() * 2 - 1) * 0.35;
            interval = 2400 + Math.random() * 3200;
        }
    }

    Behavior on gazeX { NumberAnimation { duration: 90; easing.type: Easing.OutCubic } }
    Behavior on gazeY { NumberAnimation { duration: 90; easing.type: Easing.OutCubic } }

    NumberAnimation on swayPhase {
        running: face.thinkingMouthAmount > 0.01 || face.moveSway > 0.01
        from: 0
        to: 1
        duration: 1800
        loops: Animation.Infinite
    }

    NumberAnimation on spinPhase {
        running: face.dizzyAmount > 0.01
        from: 0
        to: 1
        duration: 1600
        loops: Animation.Infinite
    }

    Timer {
        interval: 33
        repeat: true
        running: true
        onTriggered: face.idlePhase = (face.idlePhase + 0.006) % 1
    }

    Timer {
        interval: 33
        repeat: true
        running: face.listening || face.thinking || face.talking || face.emotion === "excited"
        onTriggered: face.pulse = (face.pulse + 0.035) % 1
    }

    // Repaint whenever something visual changes.
    onEmotionChanged: transitionPose()
    onTalkingChanged: transitionPose()
    onListeningChanged: transitionPose()
    onThinkingChanged: transitionPose()
    onBlinkChanged: canvas.requestPaint()
    onMouthOpenChanged: canvas.requestPaint()
    onPulseChanged: canvas.requestPaint()
    onIdlePhaseChanged: {
        canvas.requestPaint();
        particleCanvas.requestPaint();
    }
    onReactionChanged: canvas.requestPaint()
    onFaceColorChanged: canvas.requestPaint()
    onAccentColorChanged: canvas.requestPaint()
    onBodyColorChanged: bodyCanvas.requestPaint()
    onScreenColorChanged: canvas.requestPaint()
    onWidthChanged: canvas.requestPaint()
    onHeightChanged: canvas.requestPaint()
    Component.onCompleted: {
        applyPose();
        canvas.requestPaint();
    }
}
