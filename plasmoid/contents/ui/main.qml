pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtMultimedia
import QtWebSockets
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: Plasmoid.formFactor === PlasmaCore.Types.Planar ? fullRepresentation : null
    toolTipMainText: "Pip"
    toolTipSubText: "Click to pet • double-click to talk, then just pause • keep chatting after replies • drag to move"

    Layout.minimumWidth: Kirigami.Units.gridUnit * 7
    Layout.minimumHeight: Kirigami.Units.gridUnit * 7
    Layout.preferredWidth: Kirigami.Units.gridUnit * 11
    Layout.preferredHeight: Kirigami.Units.gridUnit * 11

    switchWidth: Kirigami.Units.gridUnit * 8
    switchHeight: Kirigami.Units.gridUnit * 8

    // ---------------------------------------------------------------------
    // State
    // ---------------------------------------------------------------------
    property string baseEmotion: "neutral"
    property bool listening: false
    property bool thinking: false
    property bool talking: false
    property bool connected: false
    property bool cursorTracked: false
    property bool followUpPending: false
    readonly property bool globalGaze: cursorTracked && Plasmoid.configuration.trackMouse
    property int cursorX: 0
    property int cursorY: 0

    signal moveRequested(string name)

    property double lastInteractionAt: {
        const stored = Plasmoid.configuration.lastInteraction;
        return stored > 0 ? stored * 1000 : Date.now();
    }
    property double petReactionAt: 0
    property int petBurst: 0
    property double lastPetAt: 0
    property double lastMoodShift: Date.now()
    property int reconnectDelay: 2000


    readonly property bool sleeping: baseEmotion === "sleeping"
    readonly property string currentEmotion: listening ? "listening"
                                                    : thinking ? "thinking"
                                                    : baseEmotion

    // ---------------------------------------------------------------------
    // Sounds
    // ---------------------------------------------------------------------
    SoundEffect { id: soundHappy; source: "../sounds/happy.wav" }
    SoundEffect { id: soundExcited; source: "../sounds/excited.wav" }
    SoundEffect { id: soundWake; source: "../sounds/wake.wav" }
    SoundEffect { id: soundSleepy; source: "../sounds/sleepy.wav" }
    SoundEffect { id: soundSleep; source: "../sounds/sleep.wav" }
    SoundEffect { id: soundError; source: "../sounds/error.wav" }
    SoundEffect { id: soundListen; source: "../sounds/listen.wav" }

    function playSound(name) {
        if (!Plasmoid.configuration.playSounds) {
            return;
        }
        switch (name) {
        case "happy": soundHappy.play(); break;
        case "excited": soundExcited.play(); break;
        case "wake": soundWake.play(); break;
        case "sleepy": soundSleepy.play(); break;
        case "sleep": soundSleep.play(); break;
        case "error": soundError.play(); break;
        case "listen": soundListen.play(); break;
        }
    }

    // ---------------------------------------------------------------------
    // Personality
    // ---------------------------------------------------------------------
    function touch() {
        lastInteractionAt = Date.now();
        saveTimer.restart();
    }

    function adjustAffection(delta) {
        const current = Plasmoid.configuration.affection;
        const next = Math.round(Math.max(0, Math.min(100, current + delta)));
        if (next !== current) {
            Plasmoid.configuration.affection = next;
        }
    }

    function updateMood() {
        if (listening || thinking || talking) {
            return;
        }

        const idleMinutes = (Date.now() - lastInteractionAt) / 60000;

        if (idleMinutes >= Plasmoid.configuration.sleepAfterMinutes) {
            if (baseEmotion !== "sleeping") {
                baseEmotion = "sleeping";
                playSound("sleep");
            }
            return;
        }

        if (idleMinutes >= Plasmoid.configuration.sleepyAfterMinutes) {
            if (baseEmotion !== "sleepy") {
                baseEmotion = "sleepy";
                playSound("sleepy");
            }
            return;
        }

        if (petReactionAt > 0 && Date.now() - petReactionAt < 8000) {
            return;
        }

        // Do not twitch between moods every second.
        if (Date.now() - lastMoodShift < 20000) {
            return;
        }
        lastMoodShift = Date.now();

        if (Plasmoid.configuration.affection < 25 && Math.random() < 0.25) {
            baseEmotion = "sad";
        } else if (Plasmoid.configuration.affection > 80 && Math.random() < 0.35) {
            baseEmotion = "happy";
        } else {
            baseEmotion = "neutral";
        }
    }

    function petLine() {
        const lines = [
            "hehe~", "that tickles", "again!", "mmh~", "I like you",
            "boop", "oh! hello", "you found me"
        ];
        return lines[Math.floor(Math.random() * lines.length)];
    }

    function wakeLine() {
        const lines = ["wah!", "I'm up!", "mmh? five more minutes...", "oh! you're back"];
        return lines[Math.floor(Math.random() * lines.length)];
    }

    function pet() {
        if (sleeping) {
            wake();
            return;
        }

        touch();
        const now = Date.now();
        petBurst = (now - lastPetAt < 1200) ? petBurst + 1 : 1;
        lastPetAt = now;
        petReactionAt = now;

        baseEmotion = petBurst >= 6 ? "excited" : petBurst >= 3 ? "enjoying" : "happy";
        adjustAffection(2);
        Plasmoid.configuration.petCount = Plasmoid.configuration.petCount + 1;
        playSound(baseEmotion === "excited" ? "excited" : "happy");
        showBubble(petLine());
        moveRequested(petBurst >= 6 ? "burst" : petBurst >= 3 ? "play" : "exclamation");
        petReactionTimer.restart();
    }

    function wake() {
        touch();
        baseEmotion = "surprised";
        petReactionAt = Date.now();
        adjustAffection(1);
        playSound("wake");
        showBubble(wakeLine());
        moveRequested("alert");
        wakeTimer.restart();
    }

    Timer {
        id: petReactionTimer
        interval: 7000
        onTriggered: {
            if (!root.sleeping && !root.listening && !root.thinking) {
                root.baseEmotion = "neutral";
            }
            root.updateMood();
        }
    }

    Timer {
        id: wakeTimer
        interval: 1500
        onTriggered: {
            if (!root.sleeping) {
                root.baseEmotion = "happy";
            }
            petReactionTimer.restart();
        }
    }

    Timer {
        id: saveTimer
        interval: 4000
        onTriggered: Plasmoid.configuration.lastInteraction = Math.floor(root.lastInteractionAt / 1000)
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: root.updateMood()
    }

    // ---------------------------------------------------------------------
    // Push to talk
    // ---------------------------------------------------------------------
    function startListening(followUp = false) {
        if (followUp && !Plasmoid.configuration.conversationMode) {
            return false;
        }
        if (!Plasmoid.configuration.voiceEnabled) {
            showBubble("my voice is switched off...");
            return false;
        }
        if (!connected) {
            showBubble("my brain is offline. start the Pip backend?");
            return false;
        }

        followUpTimer.stop();
        followUpPending = false;
        listening = true;
        thinking = false;
        talking = false;
        if (!followUp) {
            playSound("listen");
        }
        socket.sendTextMessage(JSON.stringify({
            type: "talk",
            action: "start",
            followUp: followUp === true
        }));
        listenTimeout.restart();
        return true;
    }

    function stopListening() {
        if (!listening) {
            return;
        }
        listening = false;
        thinking = true;
        listenTimeout.stop();
        followUpTimer.stop();
        followUpPending = false;
        socket.sendTextMessage(JSON.stringify({ type: "talk", action: "stop" }));
    }

    // A single tap pets Pip. A second tap within the window starts listening,
    // so press-and-hold stays free for Plasma's own edit mode. Once listening,
    // the backend hears the pause after your sentence and replies on its own;
    // tapping again is only an optional "send now" shortcut.
    property double lastTapAt: 0

    function handleTap() {
        followUpTimer.stop();
        followUpPending = false;
        touch();
        if (sleeping) {
            wake();
            return;
        }
        const now = Date.now();
        if (now - lastTapAt < 400) {
            lastTapAt = 0;
            petTimer.stop();
            toggleTalk();
            return;
        }
        lastTapAt = now;
        petTimer.restart();
    }

    function toggleTalk() {
        if (listening) {
            stopListening();
        } else {
            startListening();
        }
    }

    Timer {
        id: petTimer
        interval: 420
        onTriggered: root.pet()
    }

    Timer {
        id: listenTimeout
        interval: 30000
        onTriggered: {
            if (root.listening) {
                root.stopListening();
            }
        }
    }

    // Conversation mode: after a reply, lean back in for a follow-up instead
    // of making you double-click again. Any click cancels it.
    Timer {
        id: followUpTimer
        interval: 500
        onTriggered: {
            if (!Plasmoid.configuration.conversationMode
                    || !Plasmoid.configuration.voiceEnabled
                    || !root.connected
                    || root.listening || root.thinking || root.talking) {
                return;
            }
            root.startListening(true);
        }
    }

    // ---------------------------------------------------------------------
    // Backend socket
    // ---------------------------------------------------------------------
    WebSocket {
        id: socket
        url: Plasmoid.configuration.backendUrl
        active: Plasmoid.configuration.voiceEnabled || Plasmoid.configuration.trackMouse

        onStatusChanged: {
            if (socket.status === WebSocket.Open) {
                root.connected = true;
                root.reconnectDelay = 2000;
                reconnectTimer.stop();
                socket.sendTextMessage(JSON.stringify({ type: "hello", client: "plasmoid" }));
            } else if (socket.status === WebSocket.Error || socket.status === WebSocket.Closed) {
                root.connected = false;
                root.cursorTracked = false;
                followUpTimer.stop();
                root.followUpPending = false;
                if (Plasmoid.configuration.voiceEnabled || Plasmoid.configuration.trackMouse) {
                    reconnectTimer.interval = root.reconnectDelay;
                    reconnectTimer.restart();
                    root.reconnectDelay = Math.min(30000, Math.round(root.reconnectDelay * 1.6));
                }
            }
        }

        onTextMessageReceived: (message) => root.handleBackendMessage(message)
    }

    Timer {
        id: reconnectTimer
        onTriggered: {
            socket.active = false;
            Qt.callLater(function() {
                if (Plasmoid.configuration.voiceEnabled || Plasmoid.configuration.trackMouse) {
                    socket.active = true;
                }
            });
        }
    }

    function handleBackendMessage(raw) {
        let message;
        try {
            message = JSON.parse(raw);
        } catch (error) {
            console.warn("Pip: invalid backend message", raw);
            return;
        }

        switch (message.type) {
        case "hello":
        case "ready":
            connected = true;
            break;
        case "cursor":
            if (Number.isFinite(message.x) && Number.isFinite(message.y)) {
                cursorX = message.x;
                cursorY = message.y;
                cursorTracked = true;
            }
            break;
        case "state":
            if (message.value === "listening") {
                listening = true;
                thinking = false;
                talking = false;
            } else if (message.value === "thinking") {
                listening = false;
                thinking = true;
                talking = false;
            } else if (message.value === "speaking") {
                listening = false;
                thinking = false;
                talking = true;
            } else if (message.value === "idle") {
                listening = false;
                thinking = false;
                talking = false;
                if (followUpPending && Plasmoid.configuration.conversationMode) {
                    followUpPending = false;
                    followUpTimer.restart();
                } else {
                    followUpPending = false;
                }
            }
            break;
        case "reply": {
            thinking = false;
            followUpPending = true;
            const valid = ["neutral", "happy", "enjoying", "excited", "surprised", "sleepy", "sleeping", "sad", "love", "dizzy"];
            baseEmotion = (message.emotion && valid.indexOf(message.emotion) >= 0) ? message.emotion : "happy";
            if (message.text) {
                showBubble(message.text);
            }
            adjustAffection(1);
            touch();
            petReactionAt = Date.now();
            petReactionTimer.restart();
            moveRequested("notification");
            if (message.speak === false) {
                talking = false;
            }
            break;
        }
        case "error":
            listening = false;
            thinking = false;
            talking = false;
            followUpTimer.stop();
            followUpPending = false;
            showBubble(message.message || "my brain hiccuped...");
            playSound("error");
            break;
        }
    }

    // ---------------------------------------------------------------------
    // Speech bubble
    // ---------------------------------------------------------------------
    property string bubbleMessage: ""
    property bool bubbleVisible: false

    function showBubble(text) {
        if (!text) {
            return;
        }
        bubbleMessage = text;
        bubbleVisible = true;
        if (talking) {
            bubbleTimer.stop();
        } else {
            bubbleTimer.interval = Math.max(2600, Math.min(12000, 1800 + text.length * 55));
            bubbleTimer.restart();
        }
    }

    onTalkingChanged: {
        if (talking) {
            bubbleTimer.stop();
        } else if (bubbleVisible) {
            bubbleTimer.interval = Math.max(4000, Math.min(12000, 1800 + bubbleMessage.length * 55));
            bubbleTimer.restart();
        }
    }

    Timer {
        id: bubbleTimer
        onTriggered: root.bubbleVisible = false
    }

    // ---------------------------------------------------------------------
    // Full representation (desktop / expanded)
    // ---------------------------------------------------------------------
    fullRepresentation: Item {
        id: stage

        Layout.minimumWidth: Kirigami.Units.gridUnit * 7
        Layout.minimumHeight: Kirigami.Units.gridUnit * 7
        Layout.preferredWidth: Kirigami.Units.gridUnit * 11
        Layout.preferredHeight: Kirigami.Units.gridUnit * 11

        // The ball shifts away from the side the bubble is on.
        property bool bubbleRight: true
        readonly property real sideShift: root.bubbleVisible
            ? stage.width * 0.20 * (bubbleRight ? -1 : 1) : 0

        // Speech bubble beside the ball, on the side it faces.
        readonly property real ballRadius: faceItem.width / 2
        readonly property real ballCenterX: width / 2 + sideShift

        Rectangle {
            id: bubble
            visible: opacity > 0.01
            opacity: root.bubbleVisible ? 1 : 0
            width: Math.min(stage.width * 0.40, messageText.implicitWidth + 16)
            height: messageText.implicitHeight + 14
            x: Math.max(2, Math.min(stage.width - width - 2,
                   stage.bubbleRight ? stage.ballCenterX + stage.ballRadius + 6
                                     : stage.ballCenterX - stage.ballRadius - 6 - width))
            y: Math.max(2, Math.min(stage.height - height - 2, stage.height / 2 - height / 2))
            radius: 9
            color: "#f1efe9"
            border.width: 1
            border.color: "#0a0a0c"
            Behavior on opacity { NumberAnimation { duration: 200 } }

            Text {
                id: messageText
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 7
                height: implicitHeight
                text: root.bubbleMessage
                color: "#0a0a0c"
                font.pixelSize: Math.max(9, Math.min(13, stage.width * 0.06))
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.Wrap
            }

            // Tail on the edge facing the ball.
            Rectangle {
                width: 8
                height: 8
                radius: 1
                color: bubble.color
                border.width: 1
                border.color: bubble.border.color
                rotation: 45
                x: stage.bubbleRight ? -4 : bubble.width - 4
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        // Wrapper carries the bubble offset so it does not replace Face's own
        // transform, which turns and moves the ball.
        Item {
            anchors.fill: parent
            transform: Translate {
                x: stage.sideShift
                Behavior on x { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
            }

            Face {
                id: faceItem
                width: Math.min(stage.width, stage.height) * (root.bubbleVisible ? 0.52 : 0.74)
                height: width
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.verticalCenter: parent.verticalCenter
                emotion: root.currentEmotion
                listening: root.listening
                thinking: root.thinking
                talking: root.talking
                gazeLocked: root.globalGaze
                bodyColor: Plasmoid.configuration.bodyColor
                faceColor: Plasmoid.configuration.faceColor
                accentColor: Plasmoid.configuration.accentColor
                screenColor: Plasmoid.configuration.screenColor
                Behavior on width { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }

                // Hover drives the gaze. Clicks pet Pip and double-clicks talk.
                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.LeftButton
                    hoverEnabled: true
                    cursorShape: root.listening ? Qt.CrossCursor : Qt.PointingHandCursor

                    onEntered: faceItem.hovered = true
                    onExited: {
                        faceItem.hovered = false;
                        if (!root.globalGaze) {
                            faceItem.gazeX = 0;
                            faceItem.gazeY = 0;
                        }
                    }
                    onPositionChanged: function(mouse) {
                        if (root.globalGaze) {
                            return;
                        }
                        const nx = (mouse.x / width) * 2 - 1;
                        const ny = (mouse.y / height) * 2 - 1;
                        faceItem.gazeX = Math.max(-1, Math.min(1, nx)) * 0.9;
                        faceItem.gazeY = Math.max(-1, Math.min(1, ny)) * 0.45;
                    }
                    onClicked: root.handleTap()
                }
            }
        }

        Connections {
            target: root
            function onBubbleVisibleChanged() {
                if (root.bubbleVisible) {
                    stage.bubbleRight = (faceItem.gazeX + faceItem.travelX / 20) >= 0;
                }
            }
            function onMoveRequested(name) { faceItem.play(name); }
            function onCursorXChanged() { stage.updateCursorGaze(); }
            function onCursorYChanged() { stage.updateCursorGaze(); }
        }

        Timer {
            id: idleMoveTimer
            interval: 12000 + Math.random() * 18000
            repeat: true
            running: true
            onTriggered: {
                interval = 12000 + Math.random() * 18000;
                if (root.sleeping || root.listening || root.thinking || root.talking) {
                    return;
                }
                const moves = ["idle", "wink", "wide", "egg", "hexagon", "play", "orbit",
                               "swirl", "comet", "notification"];
                faceItem.play(moves[Math.floor(Math.random() * moves.length)]);
            }
        }

        function updateCursorGaze() {
            if (!root.globalGaze) {
                return;
            }

            const center = faceItem.mapToItem(null, faceItem.width / 2, faceItem.height / 2);
            const horizontalRange = Math.max(1, faceItem.width * 0.62);
            const verticalRange = Math.max(1, faceItem.height * 0.62);
            const nextX = Math.max(-1, Math.min(1, (root.cursorX - center.x) / horizontalRange));
            const nextY = Math.max(-1, Math.min(1, (root.cursorY - center.y) / verticalRange));
            faceItem.gazeX = nextX * 0.92;
            faceItem.gazeY = nextY * 0.55;
        }

        Timer {
            id: cursorGazeTimer
            interval: 33
            repeat: true
            running: root.globalGaze
            onTriggered: stage.updateCursorGaze()
            onRunningChanged: {
                if (!running) {
                    faceItem.gazeX = 0;
                    faceItem.gazeY = 0;
                }
            }
        }

        Timer {
            interval: 95
            repeat: true
            running: root.talking
            onTriggered: faceItem.mouthOpen = 0.2 + Math.random() * 0.8
            onRunningChanged: {
                if (!running) {
                    faceItem.mouthOpen = 0;
                }
            }
        }

        SequentialAnimation {
            id: popAnimation
            NumberAnimation { target: faceItem; property: "scale"; to: 1.045; duration: 110; easing.type: Easing.OutQuad }
            NumberAnimation { target: faceItem; property: "scale"; to: 1.0; duration: 190; easing.type: Easing.OutCubic }
        }

        Connections {
            target: root
            function onCurrentEmotionChanged() { popAnimation.restart(); }
        }
    }

    // ---------------------------------------------------------------------
    // Compact representation (panel)
    // ---------------------------------------------------------------------
    compactRepresentation: Item {
        Layout.minimumWidth: Kirigami.Units.iconSizes.small
        Layout.minimumHeight: Kirigami.Units.iconSizes.small
        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
        Layout.preferredHeight: Kirigami.Units.iconSizes.medium

        Face {
            id: compactFace
            anchors.fill: parent
            emotion: root.currentEmotion
            listening: root.listening
            thinking: root.thinking
            talking: root.talking
            gazeLocked: false
            bodyColor: Plasmoid.configuration.bodyColor
            faceColor: Plasmoid.configuration.faceColor
            accentColor: Plasmoid.configuration.accentColor
            screenColor: Plasmoid.configuration.screenColor
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton
            onClicked: root.pet()
        }

        Connections {
            target: root
            function onMoveRequested(name) { compactFace.play(name); }
        }
    }
}
