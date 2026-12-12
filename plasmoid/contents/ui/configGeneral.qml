import QtQuick
import QtQuick.Layouts
import org.kde.kcmutils as KCM
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

KCM.SimpleKCM {
    property alias cfg_affection: affectionSpin.value
    property alias cfg_sleepyAfterMinutes: sleepySpin.value
    property alias cfg_sleepAfterMinutes: sleepSpin.value
    property alias cfg_playSounds: soundsSwitch.checked
    property alias cfg_voiceEnabled: voiceSwitch.checked
    property alias cfg_trackMouse: trackMouseSwitch.checked
    property alias cfg_conversationMode: conversationSwitch.checked
    property alias cfg_backendUrl: backendField.text
    property alias cfg_bodyColor: bodyColorField.text
    property alias cfg_faceColor: faceColorField.text
    property alias cfg_accentColor: accentColorField.text
    property alias cfg_screenColor: screenColorField.text

    Kirigami.FormLayout {
        PlasmaComponents.Label {
            Kirigami.FormData.isSection: true
            text: i18n("Personality")
        }

        PlasmaComponents.SpinBox {
            id: affectionSpin
            Kirigami.FormData.label: i18n("Affection:")
            from: 0
            to: 100
            textFromValue: (value) => i18n("%1 / 100", value)
            valueFromText: (text) => parseInt(text)
        }

        PlasmaComponents.SpinBox {
            id: sleepySpin
            Kirigami.FormData.label: i18n("Gets sleepy after:")
            from: 1
            to: 120
            textFromValue: (value) => i18n("%1 min", value)
            valueFromText: (text) => parseInt(text)
        }

        PlasmaComponents.SpinBox {
            id: sleepSpin
            Kirigami.FormData.label: i18n("Falls asleep after:")
            from: 1
            to: 240
            textFromValue: (value) => i18n("%1 min", value)
            valueFromText: (text) => parseInt(text)
        }

        PlasmaComponents.Button {
            text: i18n("Reset mood")
            icon.name: "edit-reset"
            onClicked: {
                affectionSpin.value = 55;
                sleepySpin.value = 5;
                sleepSpin.value = 10;
            }
        }

        PlasmaComponents.Label {
            Kirigami.FormData.isSection: true
            text: i18n("Voice")
        }

        PlasmaComponents.Switch {
            id: voiceSwitch
            Kirigami.FormData.label: i18n("Voice:")
            text: i18n("Double-click to talk; Pip answers when you pause")
        }

        PlasmaComponents.Switch {
            id: trackMouseSwitch
            Kirigami.FormData.label: i18n("Eyes:")
            text: i18n("Follow the global cursor")
        }

        PlasmaComponents.Switch {
            id: conversationSwitch
            Kirigami.FormData.label: i18n("Conversation:")
            text: i18n("Keep listening after Pip replies")
        }

        PlasmaComponents.TextField {
            id: backendField
            Kirigami.FormData.label: i18n("Backend:")
            placeholderText: "ws://127.0.0.1:8787/ws"
        }

        PlasmaComponents.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 22
            opacity: 0.7
            wrapMode: Text.WordWrap
            text: i18n("Pip listens while you chat and stops by itself about a second after you stop speaking. Audio is transcribed locally; only the text is sent to the brain.")
        }

        PlasmaComponents.Label {
            Kirigami.FormData.isSection: true
            text: i18n("Sound and colour")
        }

        PlasmaComponents.Switch {
            id: soundsSwitch
            Kirigami.FormData.label: i18n("Chirps:")
            text: i18n("Play little sounds")
        }

        RowLayout {
            Kirigami.FormData.label: i18n("Shell colour:")

            PlasmaComponents.TextField {
                id: bodyColorField
                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                placeholderText: "#050506"
            }

            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit
                Layout.preferredHeight: Kirigami.Units.gridUnit
                Layout.alignment: Qt.AlignVCenter
                radius: width / 2
                color: bodyColorField.text
                border.width: 1
                border.color: Kirigami.Theme.textColor
                opacity: 0.9
            }
        }

        RowLayout {
            Kirigami.FormData.label: i18n("Face colour:")

            PlasmaComponents.TextField {
                id: faceColorField
                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                placeholderText: "#f8f6ef"
            }

            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit
                Layout.preferredHeight: Kirigami.Units.gridUnit
                Layout.alignment: Qt.AlignVCenter
                radius: width / 2
                color: faceColorField.text
                border.width: 1
                border.color: Kirigami.Theme.textColor
                opacity: 0.9
            }
        }

        RowLayout {
            Kirigami.FormData.label: i18n("Accent colour:")

            PlasmaComponents.TextField {
                id: accentColorField
                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                placeholderText: "#f8f6ef"
            }

            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit
                Layout.preferredHeight: Kirigami.Units.gridUnit
                Layout.alignment: Qt.AlignVCenter
                radius: width / 2
                color: accentColorField.text
                border.width: 1
                border.color: Kirigami.Theme.textColor
                opacity: 0.9
            }
        }

        RowLayout {
            Kirigami.FormData.label: i18n("Screen colour:")

            PlasmaComponents.TextField {
                id: screenColorField
                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                placeholderText: "#000000"
            }

            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit
                Layout.preferredHeight: Kirigami.Units.gridUnit
                Layout.alignment: Qt.AlignVCenter
                radius: width / 2
                color: screenColorField.text
                border.width: 1
                border.color: Kirigami.Theme.textColor
                opacity: 0.9
            }
        }

        PlasmaComponents.Button {
            text: i18n("Reset appearance")
            icon.name: "edit-reset"
            onClicked: {
                bodyColorField.text = "#050506";
                faceColorField.text = "#f8f6ef";
                accentColorField.text = "#f8f6ef";
                screenColorField.text = "#000000";
            }
        }
    }
}
