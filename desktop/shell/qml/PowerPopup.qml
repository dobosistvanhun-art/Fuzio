// Fúzió — kikapcsolás felugró (0.0.87, a felső sáv jobb szélén): felhasználó, verzió, kijelző ki, kijelentkezés,
// újraindítás, leállítás (a veszélyesek második kattintásra), Beállítások
import QtQuick
import FusionUI

Rectangle {
    id: pp
    color: Theme.glassBg
    radius: Theme.glass ? 14 : 0
    border.color: Theme.glassBorder
    focus: true
    Keys.onEscapePressed: shell.togglePopup("power")
    property string confirm: ""
    function reset() { confirm = "" }

    Item {
        id: head
        x: 12; y: 12; width: parent.width - 24; height: 40
        Rectangle { width: 34; height: 34; radius: 17; color: Theme.selected; anchors.verticalCenter: parent.verticalCenter
            Text { anchors.centerIn: parent; text: shell.user.substring(0, 1).toUpperCase(); color: Theme.text
                   font.family: Theme.font; font.bold: true; font.pixelSize: 15 } }
        Column {
            x: 46; anchors.verticalCenter: parent.verticalCenter
            Text { text: shell.user; color: Theme.text; font.family: Theme.font; font.pixelSize: 14; font.bold: true }
            Text { text: shell.version; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
        }
        FToolButton { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                      icon: "settings"; tip: "Beállítások"; onClicked: { shell.togglePopup("power"); shell.run("fusion-settings") } }
    }
    Rectangle { x: 8; y: head.y + head.height + 8; width: parent.width - 16; height: 1; color: Theme.border }

    Column {
        x: 8; y: head.y + head.height + 16; width: parent.width - 16
        spacing: 2
        Repeater {
            model: [["screen", "Kijelző ki  (Ctrl+Alt+K)", "display"], ["logout", "Kijelentkezés", "logout"],
                    ["reboot", "Újraindítás", "restart"], ["poweroff", "Leállítás", "power"]]
            Rectangle {
                width: parent.width; height: 38; radius: Theme.radius
                color: pp.confirm === modelData[0] ? "#3b1d1f" : (pma.containsMouse ? Theme.hover : "transparent")
                FIcon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: modelData[2]; size: 16 }
                Text { x: 40; anchors.verticalCenter: parent.verticalCenter
                       text: pp.confirm === modelData[0] ? (modelData[1] + "? Kattints újra") : modelData[1]
                       color: pp.confirm === modelData[0] ? Theme.danger : Theme.text; font.family: Theme.font; font.pixelSize: 13 }
                MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true
                    onClicked: modelData[0] === "screen" ? (shell.togglePopup("power"), shell.screenOff())
                               : (pp.confirm === modelData[0] ? shell.power(modelData[0]) : pp.confirm = modelData[0]) }
            }
        }
    }
}
