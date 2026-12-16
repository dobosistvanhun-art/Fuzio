// Fúzió — a dokk jobb gombos menüje (0.0.87): a program ablakai, új ablak, rögzítés, sorrend, bezárás
import QtQuick
import FusionUI

Rectangle {
    id: dm
    color: Theme.glassBg
    radius: Theme.glass ? 14 : 0
    border.color: Theme.glassBorder
    focus: true
    Keys.onEscapePressed: shell.togglePopup("dockmenu")
    readonly property var it: shell.dockMenuItem && shell.dockMenuItem.key ? shell.dockMenuItem : ({ windows: [], name: "", appId: "", pinned: false, key: "" })
    implicitHeight: col.implicitHeight + 16
    function reset() {}

    component Item_: Rectangle {
        id: mi
        property string text: ""
        property string icon: ""
        property bool danger: false
        property bool bold: false
        signal clicked()
        width: col.width; height: 30; radius: Theme.radius
        color: ma.containsMouse ? Theme.hover : "transparent"
        FIcon { visible: mi.icon !== ""; x: 8; anchors.verticalCenter: parent.verticalCenter; name: mi.icon; size: 14 }
        Text { x: mi.icon !== "" ? 30 : 10; width: parent.width - x - 8; anchors.verticalCenter: parent.verticalCenter
               text: mi.text; elide: Text.ElideRight; color: mi.danger ? Theme.danger : Theme.text
               font.family: Theme.font; font.pixelSize: 13; font.bold: mi.bold }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: mi.clicked() }
    }

    Column {
        id: col
        x: 8; y: 8; width: parent.width - 16; spacing: 1
        Text { width: parent.width; text: dm.it.name; elide: Text.ElideRight; color: Theme.dim; leftPadding: 4; bottomPadding: 4
               font.family: Theme.font; font.pixelSize: 11; font.bold: true }
        Repeater {
            model: dm.it.windows
            Item_ { icon: modelData.active ? "check" : ""; text: modelData.title + (modelData.desktop >= 0 && modelData.desktop !== shell.desktop
                                                                                    ? "  (" + (modelData.desktop + 1) + ". asztal)" : "")
                    bold: modelData.active
                    onClicked: { shell.togglePopup("dockmenu"); shell.activateWindow(modelData.id) } }
        }
        Rectangle { visible: dm.it.windows.length > 0; width: parent.width; height: 1; color: Theme.border }
        Item_ { visible: dm.it.appId !== ""; icon: "plus"; text: dm.it.windows.length ? "Új ablak" : "Indítás"
                onClicked: { shell.togglePopup("dockmenu"); shell.launch(dm.it.appId) } }
        Item_ { visible: dm.it.appId !== ""; icon: dm.it.pinned ? "close" : "check"
                text: dm.it.pinned ? "Levétel a dokkról" : "Rögzítés a dokkra"
                onClicked: { shell.dockPin(dm.it.appId, !dm.it.pinned); shell.togglePopup("dockmenu") } }
        Row {
            visible: dm.it.pinned
            spacing: 4
            Item_ { width: (col.width - 4) / 2; text: "◀  Balra"; onClicked: shell.dockMove(dm.it.appId, -1) }
            Item_ { width: (col.width - 4) / 2; text: "Jobbra  ▶"; onClicked: shell.dockMove(dm.it.appId, 1) }
        }
        Item_ { visible: dm.it.windows.length > 0; icon: "close"; danger: true
                text: dm.it.windows.length > 1 ? "Mind a(z) " + dm.it.windows.length + " ablak bezárása" : "Bezárás"
                onClicked: { shell.togglePopup("dockmenu"); shell.dockCloseAll(dm.it.key) } }
    }
}
