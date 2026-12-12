pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import "../plasmoid/contents/ui" as Pip

Window {
    id: win
    width: 380
    height: 420
    visible: true
    color: "#141a21"
    title: "Pip — bubble preview"

    Item {
        id: board
        anchors.fill: parent

        Rectangle {
            id: bubble
            width: Math.min(board.width * 0.92, messageText.implicitWidth + 20)
            height: messageText.implicitHeight + 14
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 12
            radius: 9
            color: "#f1efe9"
            border.width: 1
            border.color: "#0a0a0c"

            Text {
                id: messageText
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 7
                height: implicitHeight
                text: "Somewhere out there, a cookie is waiting for someone, and you are exactly the kind of someone it hopes for. Have a sweet day!"
                color: "#0a0a0c"
                font.pixelSize: 12
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.Wrap
            }

            Rectangle {
                width: 8
                height: 8
                radius: 1
                color: bubble.color
                border.width: 1
                border.color: bubble.border.color
                rotation: 45
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.verticalCenter: parent.bottom
            }
        }

        Pip.Face {
            id: faceItem
            width: Math.min(board.width, board.height) * 0.62
            height: width
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 10
            emotion: "love"
            talking: false
        }
    }

    Timer {
        interval: 1400
        running: true
        onTriggered: {
            board.grabToImage(function(result) {
                result.saveToFile("/tmp/pip-bubble-preview.png");
                Qt.callLater(Qt.quit);
            }, Qt.size(board.width, board.height));
        }
    }
}
