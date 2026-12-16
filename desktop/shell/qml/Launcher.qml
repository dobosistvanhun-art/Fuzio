// Fúzió — indító (0.0.87, COSMIC-szerű; Super): középre nyíló kereső — programok, beállítás-oldalak, fájlok
// Üres keresőnél a gyakran használt programok. ↑ / ↓ választ, Enter indít, Esc bezár. Az összes program: Super+A.
import QtQuick
import FusionUI

Rectangle {
    id: menu
    color: Theme.glassBg
    radius: Theme.glass ? 14 : 0
    border.color: Theme.glassBorder; border.width: 1
    focus: true
    property string filter: ""
    property int cur: 0

    function reset() { search.text = ""; cur = 0; search.forceActiveFocus() }
    function norm(s) { return (s || "").toLowerCase() }
    function frequent() {
        var f = shell.apps.filter(a => !a.search_only && a.launches > 0).sort((x, y) => y.launches - x.launches).slice(0, 7)
        if (f.length) return f
        return shell.apps.filter(a => !a.search_only && a.installed).slice(0, 7)
    }
    function groupName(id) { var g = shell.allGroups.find(x => x.id === id); return g ? g.name : id }
    function shown() {
        var f = norm(filter)
        if (f === "") return frequent()
        return shell.apps.filter(a => norm(a.name).indexOf(f) >= 0 || norm(a.desc).indexOf(f) >= 0 || norm(a.keywords).indexOf(f) >= 0)
               .concat(menu.fileHits)
    }
    // fájlok is (0.0.55): a saját mappa és a Tárhely fájlnevei — kis késleltetéssel, gépelés közben nem keres minden betűre
    property var fileHits: []
    Timer { id: ft; interval: 180; onTriggered: menu.fileHits = menu.filter.length >= 2 ? shell.searchFiles(menu.filter) : [] }
    onFilterChanged: { if (filter.length < 2) fileHits = []; ft.restart() }
    property var items: { filter; shell.apps; fileHits; return shown() }
    onItemsChanged: cur = 0
    function launch(i) {
        if (i < 0 || i >= items.length) return
        if (items[i].isFile) shell.openPath(items[i].path)
        else shell.launch(items[i].id)
    }

    // keresőmező
    Rectangle {
        id: box
        x: 14; y: 14; width: parent.width - 28; height: 44; radius: Theme.radius + 4
        color: Theme.base; border.color: search.activeFocus ? Theme.accent : Theme.border; border.width: search.activeFocus ? 2 : 1
        FIcon { id: sic; name: "search"; size: 18; x: 14; anchors.verticalCenter: parent.verticalCenter; opacity: 0.8 }
        TextInput {
            id: search
            anchors.left: sic.right; anchors.leftMargin: 12; anchors.right: parent.right; anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.text; font.family: Theme.font; font.pixelSize: 16
            selectByMouse: true
            FTextMenu {}
            onTextChanged: menu.filter = text
            Keys.onEscapePressed: shell.hideMenu()
            Keys.onReturnPressed: menu.launch(menu.cur)
            Keys.onEnterPressed: menu.launch(menu.cur)
            Keys.onDownPressed: menu.cur = Math.min(menu.items.length - 1, menu.cur + 1)
            Keys.onUpPressed: menu.cur = Math.max(0, menu.cur - 1)
            Text { anchors.verticalCenter: parent.verticalCenter; visible: !search.text
                   text: "Keresés: programok, beállítások, fájlok…"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 15 }
        }
    }

    Text { id: head; x: 26; y: 70
           text: menu.filter ? "Találatok" : (shell.apps.some(a => a.launches > 0) ? "Gyakran használt" : "Programok")
           color: Theme.dim; font.family: Theme.font; font.pixelSize: 11; font.bold: true }

    ListView {
        id: list
        x: 10; y: 88; width: parent.width - 20; height: parent.height - y - foot.height - 4
        clip: true; spacing: 2
        model: menu.items
        currentIndex: menu.cur
        boundsBehavior: Flickable.StopAtBounds
        delegate: Rectangle {
            width: list.width; height: 46; radius: Theme.radius + 2
            color: index === menu.cur ? Theme.selected : (ima.containsMouse ? Theme.hover : "transparent")
            Rectangle { visible: index === menu.cur; x: 0; y: 12; width: 3; height: 22; radius: 1.5; color: Theme.accent }
            FIcon { id: ico; x: 12; anchors.verticalCenter: parent.verticalCenter; name: modelData.iconFile || ("app-" + modelData.icon); size: 28
                    opacity: modelData.installed ? 1 : 0.5 }
            Column {
                anchors.left: ico.right; anchors.leftMargin: 12; anchors.right: parent.right; anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                Text { width: parent.width; text: modelData.name; elide: Text.ElideRight
                       color: modelData.installed ? Theme.text : Theme.dim; font.family: Theme.font; font.pixelSize: 14 }
                Text { width: parent.width
                       text: menu.filter && !modelData.search_only && !modelData.isFile ? menu.groupName(modelData.group) + "  ·  " + modelData.desc : modelData.desc
                       elide: modelData.isFile ? Text.ElideMiddle : Text.ElideRight
                       color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
            }
            MouseArea { id: ima; anchors.fill: parent; hoverEnabled: true
                onEntered: menu.cur = index
                onClicked: menu.launch(index) }
        }
        Text { anchors.centerIn: parent; visible: menu.items.length === 0; text: menu.filter ? "Nincs találat" : ""
               color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }
    }

    // lábléc: billentyűk
    Rectangle {
        id: foot
        anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 1
        height: 34; color: Theme.panel
        Rectangle { width: parent.width; height: 1; color: Theme.border }
        Text { x: 14; anchors.verticalCenter: parent.verticalCenter
               text: "Enter: indítás   ·   Esc: bezárás   ·   Super+A: összes program   ·   Super+W: asztalok"
               color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
        MouseArea { anchors.right: parent.right; width: 120; height: parent.height; cursorShape: Qt.PointingHandCursor
                    onClicked: shell.toggleLibrary()
                    Text { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                           text: "Összes program ›"; color: Theme.accent; font.family: Theme.font; font.pixelSize: 12 } }
    }
}
