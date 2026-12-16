// Fúzió — Fúzió Shell: felső sáv (0.0.87, COSMIC-szerű elrendezés; X11 + JWM)
// bal: asztalok (áttekintő), Programok | közép: óra, dátum (naptár) | jobb: eszközök, meghajtók, Wi-Fi, hang, értesítések, kikapcsolás
// Billentyűk: Super = indító, Super+A = programtár, Super+W = áttekintő, Ctrl+Alt+← / → = asztalváltás (a Tab nem kell).
import QtQuick
import FusionUI

Rectangle {
    id: bar
    color: Theme.glassBar
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: "#1b2330" }

    component Pill: Rectangle {
        id: pb
        property string tip: ""
        property bool on: false
        signal clicked()
        signal middle()
        signal wheel(int delta)
        default property alias content: inner.data
        height: 26; width: inner.childrenRect.width + 20; radius: 13
        anchors.verticalCenter: parent ? parent.verticalCenter : undefined
        color: on ? Theme.selected : (pma.containsMouse ? Theme.hover : "transparent")
        Item { id: inner; x: 10; width: childrenRect.width; height: parent.height }
        MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                    onClicked: (m) => m.button === Qt.MiddleButton ? pb.middle() : pb.clicked()
                    onWheel: (w) => pb.wheel(w.angleDelta.y) }
        ToolTipLite { text: pb.tip; show: pma.containsMouse }
    }

    // --- bal oldal ---
    Row {
        anchors.left: parent.left; anchors.leftMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        spacing: 4
        Pill {
            on: shell.overlay === "overview"
            tip: "Asztalok áttekintése (Super+W)\nGörgetés: asztalváltás (Ctrl+Alt+← / →)"
            onClicked: shell.toggleOverview()
            onWheel: (d) => shell.setDesktop(d > 0 ? Math.max(0, shell.desktop - 1) : Math.min(shell.desktopCount - 1, shell.desktop + 1))
            Row {
                spacing: 5; anchors.verticalCenter: parent.verticalCenter
                Repeater {
                    model: shell.desktopCount
                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: index === shell.desktop ? 18 : 8; height: 8; radius: 4
                        color: index === shell.desktop ? Theme.accent : (shell.windows.some(w => w.desktop === index) ? Theme.dim : "#3a4554")
                        Behavior on width { NumberAnimation { duration: 120 } }
                    }
                }
            }
        }
        Pill {
            on: shell.overlay === "library"
            tip: "Az összes program (Super+A)"
            onClicked: shell.toggleLibrary()
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Programok"; color: Theme.text
                   font.family: Theme.font; font.pixelSize: 13 }
        }
    }

    // --- közép: óra ---
    Pill {
        anchors.centerIn: parent
        on: shell.popup === "calendar"
        tip: shell.clock.long || ""
        onClicked: shell.togglePopup("calendar")
        Row {
            spacing: 8; anchors.verticalCenter: parent.verticalCenter
            Text { text: shell.clock.date || ""; color: Theme.dim; font.family: Theme.font; font.pixelSize: 12
                   anchors.verticalCenter: parent.verticalCenter }
            Text { text: shell.clock.time || ""; color: Theme.text; font.family: Theme.font; font.pixelSize: 14; font.bold: true
                   anchors.verticalCenter: parent.verticalCenter }
        }
    }

    // --- jobb oldal ---
    Row {
        anchors.right: parent.right; anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2

        // soros eszközök (lézer, 3D nyomtató): csatlakoztatva színesen, különben halványan
        Repeater {
            model: shell.devices
            Pill {
                tip: modelData.name + (modelData.present ? ": csatlakoztatva (" + modelData.dev + ")" : ": nincs csatlakoztatva")
                onClicked: shell.run("fusion-settings devices")
                FIcon { name: modelData.role; size: 16; y: 5; opacity: modelData.present ? 1 : 0.35 }
                Rectangle { x: 11; y: 15; width: 7; height: 7; radius: 3.5; visible: modelData.present; color: Theme.ok
                            border.color: Theme.base; border.width: 1 }
            }
        }
        // cserélhető meghajtók
        Pill {
            visible: shell.media.length > 0
            tip: "Meghajtók: " + shell.media.map(m => m.name).join(", ")
            onClicked: shell.run("fusion-files " + (shell.media.length ? shell.media[0].path : ""))
            FIcon { name: "drive-usb"; size: 16; y: 5 }
        }
        // Wi-Fi
        Pill {
            tip: shell.wifi.state === "connected" ? ("Wi-Fi: " + shell.wifi.ssid + (shell.wifi.ip ? "\n" + shell.wifi.ip : ""))
                                                  : ("Wi-Fi: " + (shell.wifi.state || "nincs"))
            onClicked: shell.run("fusion-settings wifi")
            Row {
                spacing: 6; anchors.verticalCenter: parent.verticalCenter
                FSignal { level: shell.wifi.state === "connected" ? shell.wifi.level : 0; anchors.verticalCenter: parent.verticalCenter
                          on: Theme.text }
                Text {
                    text: shell.wifi.state === "connected" ? shell.wifi.ssid : "nincs kapcsolat"
                    width: Math.min(implicitWidth, 140); elide: Text.ElideRight
                    color: shell.wifi.state === "connected" ? Theme.text : Theme.dim
                    font.family: Theme.font; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
        // hang: kattintás → felugró, görgetés → hangerő
        Pill {
            on: shell.popup === "sound"
            tip: !shell.sound.ok ? "Hang: a hangkiszolgáló nem fut" : (!shell.sound.hasOutput ? "Hang: nincs kimenet"
                 : ("Hangerő: " + shell.sound.volume + "%" + (shell.sound.mute ? " (némítva)" : "") + (shell.sound.sinkDesc ? "\n" + shell.sound.sinkDesc : "")
                    + "\n(görgetés: hangerő, középső gomb: némítás)"))
            onClicked: shell.togglePopup("sound")
            onMiddle: shell.soundToggleMute()
            onWheel: (d) => shell.soundStep(d > 0 ? 5 : -5)
            FIcon { name: shell.sound.icon || "volume-mute"; size: 16; y: 5; opacity: shell.sound.ok && !shell.sound.mute ? 1 : 0.5 }
        }
        // értesítések
        Pill {
            on: shell.popup === "center"
            tip: shell.unread ? (shell.unread + " új értesítés") : "Értesítések"
            onClicked: shell.togglePopup("center")
            FIcon { name: "bell"; size: 16; y: 5; opacity: shell.notifications.length ? 1 : 0.6 }
            Rectangle {
                visible: shell.unread > 0
                x: 9; y: 1; height: 14; width: Math.max(14, cnt.implicitWidth + 7); radius: 7; color: Theme.accent
                Text { id: cnt; anchors.centerIn: parent; text: shell.unread > 9 ? "9+" : shell.unread; color: "white"
                       font.family: Theme.font; font.pixelSize: 9; font.bold: true }
            }
        }
        // kikapcsolás, kijelentkezés, felhasználó
        Pill {
            on: shell.popup === "power"
            tip: "Kikapcsolás, újraindítás, kijelentkezés"
            onClicked: shell.togglePopup("power")
            FIcon { name: "power"; size: 16; y: 5 }
        }
    }
}
