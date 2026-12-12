pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import "../plasmoid/contents/ui" as Pip

Window {
    id: win
    width: 880
    height: 760
    visible: true
    title: "Pip — emotion sheet"
    color: "#12161c"

    Item {
        id: board
        anchors.fill: parent

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 18
            text: "Pip"
            color: "#e8f6ff"
            font.pixelSize: 24
            font.bold: true
        }

        Grid {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 62
            columns: 4
            rowSpacing: 14
            columnSpacing: 14

            Repeater {
                model: [
                    { name: "neutral", emotion: "neutral" },
                    { name: "happy", emotion: "happy" },
                    { name: "enjoying", emotion: "enjoying" },
                    { name: "excited", emotion: "excited" },
                    { name: "surprised", emotion: "surprised" },
                    { name: "sleepy", emotion: "sleepy" },
                    { name: "sleeping", emotion: "sleeping" },
                    { name: "listening", emotion: "listening", listening: true },
                    { name: "thinking", emotion: "thinking", thinking: true },
                    { name: "sad", emotion: "sad" },
                    { name: "love", emotion: "love" },
                    { name: "talking", emotion: "neutral", talking: true, mouthOpen: 0.8 }
                ]

                delegate: Item {
                    required property var modelData

                    width: 200
                    height: 212

                    Pip.Face {
                        id: sample
                        width: 190
                        height: 190
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.top: parent.top
                        emotion: modelData.emotion
                        listening: modelData.listening === true
                        thinking: modelData.thinking === true
                        talking: modelData.talking === true
                        mouthOpen: modelData.mouthOpen === undefined ? 0 : modelData.mouthOpen
                        pulse: 0.3
                    }

                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        text: modelData.name
                        color: "#8fa6b8"
                        font.pixelSize: 13
                    }
                }
            }
        }
    }

    Timer {
        interval: 1600
        running: true
        onTriggered: {
            board.grabToImage(function(result) {
                result.saveToFile("/tmp/pip-emotions.png");
                Qt.callLater(Qt.quit);
            }, Qt.size(board.width, board.height));
        }
    }
}
