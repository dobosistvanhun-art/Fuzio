// Fúzió — programtár (0.0.87, COSMIC-szerű; Super+A): az összes program rácsban, csoportonként
// Gépelés: szűrés · nyilak: választás · Enter: indítás · Esc: bezárás
// Jobb gomb egy programon: rögzítés a dokkra / levétel, melyik csoportban legyen.
import QtQuick
import FusionUI

Rectangle {
    id: lib
    color: Theme.bg
    border.color: Theme.border; border.width: 1
    focus: true
    property string filter: ""
    property string group: "osszes"
    property int cur: 0
    property var ctx: null

    function reset() { search.text = ""; group = "osszes"; cur = 0; ctx = null; search.forceActiveFocus() }
    function norm(s) { return (s || "").toLowerCase() }
    function pinned(id) { return shell.dock.some(d => d.pinned && d.appId === id) }
    property var tabs: {
        shell.apps
        var l = [{ id: "osszes", name: "Összes" }]
        if (shell.apps.some(a => a.launches > 0)) l.push({ id: "gyakori", name: "Gyakran használt" })
        return l.concat(shell.groups)
    }
    property var items: {
        filter; group; shell.apps
        var f = norm(filter)
        var all = shell.apps.filter(a => !a.search_only)
        if (f !== "") return all.filter(a => norm(a.name).indexOf(f) >= 0 || norm(a.desc).indexOf(f) >= 0 || norm(a.keywords).indexOf(f) >= 0)
        if (group === "gyakori") return all.filter(a => a.launches > 0).sort((x, y) => y.launches - x.launches)
        if (group !== "osszes") all = all.filter(a => a.group === group)
        return all.slice().sort((x, y) => x.name.localeCompare(y.name, "hu"))
    }
    onItemsChanged: cur = 0
    readonly property int cols: Math.max(1, Math.floor(grid.width / grid.cellWidth))

    // fejléc: kereső + csoportok
    Rectangle {
        id: box
        anchors.horizontalCenter: parent.horizontalCenter; y: 18
        width: Math.min(560, parent.width - 40); height: 42; radius: Theme.radius + 4
        color: Theme.base; border.color: search.activeFocus ? Theme.accent : Theme.border; border.width: search.activeFocus ? 2 : 1
        FIcon { id: sic; name: "search"; size: 18; x: 14; anchors.verticalCenter: parent.verticalCenter; opacity: 0.8 }
        TextInput {
            id: search
            anchors.left: sic.right; anchors.leftMargin: 12; anchors.right: parent.right; anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.text; font.family: Theme.font; font.pixelSize: 15
            selectByMouse: true
            FTextMenu {}
            onTextChanged: { lib.filter = text; lib.ctx = null }
            Keys.onEscapePressed: lib.ctx ? lib.ctx = null : shell.hideMenu()
            Keys.onReturnPressed: if (lib.items.length) shell.launch(lib.items[lib.cur].id)
            Keys.onEnterPressed: if (lib.items.length) shell.launch(lib.items[lib.cur].id)
            Keys.onRightPressed: (e) => { if (search.text === "" || search.cursorPosition === search.text.length) { lib.cur = Math.min(lib.items.length - 1, lib.cur + 1); e.accepted = true } else e.accepted = false }
            Keys.onLeftPressed: (e) => { if (search.text === "" || search.cursorPosition === 0) { lib.cur = Math.max(0, lib.cur - 1); e.accepted = true } else e.accepted = false }
            Keys.onDownPressed: lib.cur = Math.min(lib.items.length - 1, lib.cur + lib.cols)
            Keys.onUpPressed: lib.cur = Math.max(0, lib.cur - lib.cols)
            Keys.onPressed: (e) => {
                if (e.key === Qt.Key_PageDown || e.key === Qt.Key_PageUp) {
                    var i = lib.tabs.findIndex(t => t.id === lib.group)
                    lib.group = lib.tabs[Math.max(0, Math.min(lib.tabs.length - 1, i + (e.key === Qt.Key_PageDown ? 1 : -1)))].id
                    e.accepted = true
                }
            }
            Text { anchors.verticalCenter: parent.verticalCenter; visible: !search.text; text: "Programok keresése…"
                   color: Theme.dim; font.family: Theme.font; font.pixelSize: 14 }
        }
    }
    Row {
        id: tabRow
        visible: lib.filter === ""
        anchors.horizontalCenter: parent.horizontalCenter
        y: box.y + box.height + 12
        spacing: 6
        Repeater {
            model: lib.tabs
            Rectangle {
                height: 28; width: tt.implicitWidth + 24; radius: 14
                color: modelData.id === lib.group ? Theme.accent : (tma.containsMouse ? Theme.hover : Theme.base)
                border.color: modelData.id === lib.group ? Theme.accent : Theme.border
                Text { id: tt; anchors.centerIn: parent; text: modelData.name; color: modelData.id === lib.group ? "white" : Theme.text
                       font.family: Theme.font; font.pixelSize: 12; font.bold: modelData.id === lib.group }
                MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true
                            onClicked: { lib.group = modelData.id; lib.ctx = null; search.forceActiveFocus() } }
            }
        }
    }

    GridView {
        id: grid
        x: 24; y: tabRow.y + (tabRow.visible ? tabRow.height + 16 : 0)
        width: parent.width - 48; height: parent.height - y - 18
        cellWidth: 132; cellHeight: 118
        clip: true
        model: lib.items
        currentIndex: lib.cur
        boundsBehavior: Flickable.StopAtBounds
        delegate: Rectangle {
            width: grid.cellWidth - 8; height: grid.cellHeight - 8; radius: Theme.radius + 4
            color: index === lib.cur ? Theme.selected : (gma.containsMouse ? Theme.hover : "transparent")
            border.color: index === lib.cur ? Theme.accent : "transparent"
            FIcon { anchors.horizontalCenter: parent.horizontalCenter; y: 14; size: 48
                    name: modelData.iconFile || ("app-" + modelData.icon); opacity: modelData.installed ? 1 : 0.5 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 70; width: parent.width - 12
                   horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
                   text: modelData.name; color: modelData.installed ? Theme.text : Theme.dim
                   font.family: Theme.font; font.pixelSize: 12 }
            Rectangle { visible: lib.pinned(modelData.id); x: parent.width - 16; y: 8; width: 7; height: 7; radius: 3.5; color: Theme.accent }
            MouseArea { id: gma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onEntered: if (!lib.ctx) lib.cur = index
                onClicked: (m) => { if (m.button === Qt.RightButton) { lib.cur = index; lib.ctx = modelData } else shell.launch(modelData.id) } }
            ToolTipLite { text: modelData.desc || ""; show: gma.containsMouse && !lib.ctx }
        }
        Text { anchors.centerIn: parent; visible: lib.items.length === 0; text: lib.filter ? "Nincs találat" : "Üres csoport"
               color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }
    }

    // jobb gombos menü: dokk, csoport
    MouseArea { visible: !!lib.ctx; anchors.fill: parent; z: 9; onClicked: lib.ctx = null }
    Rectangle {
        id: ctxBox
        visible: !!lib.ctx
        z: 10
        width: 260; height: cc.implicitHeight + 16; radius: Theme.radius
        anchors.centerIn: parent
        color: Theme.panel; border.color: Theme.accent
        Column {
            id: cc; x: 8; y: 8; width: parent.width - 16; spacing: 1
            Text { width: parent.width; text: lib.ctx ? lib.ctx.name : ""; elide: Text.ElideRight; bottomPadding: 6
                   color: Theme.text; font.family: Theme.font; font.pixelSize: 13; font.bold: true }
            Rectangle {
                width: cc.width; height: 30; radius: Theme.radius
                color: pma.containsMouse ? Theme.hover : "transparent"
                property bool on: !!lib.ctx && lib.pinned(lib.ctx.id)
                FIcon { x: 6; anchors.verticalCenter: parent.verticalCenter; name: parent.on ? "close" : "star"; size: 14 }
                Text { x: 28; anchors.verticalCenter: parent.verticalCenter; text: parent.on ? "Levétel a dokkról" : "Rögzítés a dokkra"
                       color: Theme.text; font.family: Theme.font; font.pixelSize: 12 }
                MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true
                            onClicked: { shell.dockPin(lib.ctx.id, !parent.on); lib.ctx = null; search.forceActiveFocus() } }
            }
            Text { width: parent.width; text: "Csoport:"; topPadding: 8; bottomPadding: 3
                   color: Theme.dim; font.family: Theme.font; font.pixelSize: 11; font.bold: true }
            Repeater {
                model: shell.allGroups
                Rectangle {
                    width: cc.width; height: 26; radius: Theme.radius
                    color: cma.containsMouse ? Theme.hover : "transparent"
                    property bool on: !!lib.ctx && lib.ctx.group === modelData.id
                    FIcon { x: 6; anchors.verticalCenter: parent.verticalCenter; name: parent.on ? "check" : modelData.icon; size: 14 }
                    Text { x: 28; anchors.verticalCenter: parent.verticalCenter
                           text: modelData.name + (lib.ctx && lib.ctx.autoGroup === modelData.id ? "  (automatikus)" : "")
                           color: parent.on ? Theme.accent : Theme.text; font.family: Theme.font; font.pixelSize: 12 }
                    MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true
                        onClicked: { var id = lib.ctx.id; var g = modelData.id === lib.ctx.autoGroup ? "" : modelData.id
                                     lib.ctx = null; shell.setAppGroup(id, g); search.forceActiveFocus() } }
                }
            }
        }
    }
}
