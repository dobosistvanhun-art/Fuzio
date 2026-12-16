// Fúzió — asztalok áttekintése (0.0.87, COSMIC-szerű; Super+W; 0.0.88: 2×2-es rács, négy asztal)
// Minden asztal kicsinyített képe és az ablakai. Kattintás az asztalra: oda vált · kattintás egy ablakra: előre hozza ·
// egy ablakot egy másik asztalra húzva oda kerül · Esc / Super+W: bezárás · nyilak: asztal választása, Enter: váltás.
// A nem aktuális asztal képe az utolsó ott-tartózkodáskor készült.
import QtQuick
import FusionUI

Rectangle {
    id: ov
    color: Theme.glass ? Qt.rgba(0.03, 0.03, 0.07, Theme.blur ? 0.72 : 0.90) : "#0a0e13"
    focus: true
    property int sel: shell.desktop
    property var drag: null          // a húzott ablak
    property int hover: -1           // a húzás alatti asztal
    function reset() { sel = shell.desktop; drag = null; hover = -1; ov.forceActiveFocus() }
    Keys.onEscapePressed: shell.hideMenu()
    Keys.onLeftPressed: sel = Math.max(0, sel - 1)
    Keys.onRightPressed: sel = Math.min(shell.desktopCount - 1, sel + 1)
    Keys.onUpPressed: if (sel - cols >= 0) sel -= cols
    Keys.onDownPressed: if (sel + cols < shell.desktopCount) sel += cols
    Keys.onReturnPressed: shell.overviewPick(sel)
    Keys.onEnterPressed: shell.overviewPick(sel)
    MouseArea { anchors.fill: parent; onClicked: shell.hideMenu() }

    Text { anchors.horizontalCenter: parent.horizontalCenter; y: 40; text: "Asztalok"
           color: Theme.text; font.family: Theme.font; font.pixelSize: 22; font.bold: true }
    Text { anchors.horizontalCenter: parent.horizontalCenter; y: 74
           text: "Kattints egy asztalra a váltáshoz · húzz át egy ablakot egy másik asztalra · Esc: bezárás"
           color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }

    // négy asztalnál 2×2, kevesebbnél egy sor; a kártya akkora, hogy a sorok (kép + felirat + ablakok) elférjenek
    readonly property int cols: shell.desktopCount > 2 ? 2 : Math.max(1, shell.desktopCount)
    readonly property int rows: Math.ceil(shell.desktopCount / cols)
    readonly property real aspect: height / Math.max(1, width)
    readonly property int cardW: Math.max(120, Math.min(620, (width - 80 - (cols - 1) * 40) / cols,
                                                        ((height - 150 - rows * 92) / rows) / aspect))
    readonly property int cardH: Math.round(cardW * aspect)

    Grid {
        id: cards
        anchors.horizontalCenter: parent.horizontalCenter
        y: 112
        columns: ov.cols
        columnSpacing: 40; rowSpacing: 14
        Repeater {
            id: rep
            model: shell.desktopCount
            delegate: Column {
                id: col
                spacing: 12
                property int desk: index
                property var wins: shell.windows.filter(w => w.desktop === index)
                Rectangle {
                    id: card
                    width: ov.cardW; height: ov.cardH; radius: Theme.radius + 4
                    color: Theme.glass ? Qt.rgba(0.08, 0.08, 0.15, Theme.blur ? 0.6 : 0.95) : Theme.panel
                    border.width: index === shell.desktop || index === ov.sel || index === ov.hover ? 3 : 1
                    border.color: index === ov.hover ? Theme.ok : (index === ov.sel ? Theme.accent : (index === shell.desktop ? Theme.accentDim : Theme.border))
                    clip: true
                    Image {
                        anchors.fill: parent; anchors.margins: parent.border.width
                        source: shell.thumbs[index] || ""
                        fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false
                        visible: status === Image.Ready
                    }
                    Text { anchors.centerIn: parent; visible: !shell.thumbs[index]
                           text: col.wins.length ? "(még nincs képe)" : "üres asztal"; color: Theme.dim
                           font.family: Theme.font; font.pixelSize: 13 }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; onEntered: ov.sel = index
                                onClicked: shell.overviewPick(index) }
                }
                Text { anchors.horizontalCenter: parent.horizontalCenter
                       text: (index + 1) + ". asztal" + (index === shell.desktop ? "  (most)" : "") + "  ·  " + col.wins.length + " ablak"
                       color: index === shell.desktop ? Theme.text : Theme.dim; font.family: Theme.font; font.pixelSize: 13
                       font.bold: index === shell.desktop }
                // az asztal ablakai: kattintás előre hozza, húzással másik asztalra kerül
                Flow {
                    width: ov.cardW; spacing: 6; height: Math.min(implicitHeight, 70); clip: true
                    Repeater {
                        model: col.wins
                        Rectangle {
                            id: chip
                            height: 32; width: Math.min(ov.cardW, ct.implicitWidth + 44); radius: 16
                            color: cma.containsMouse ? Theme.hover : Theme.base
                            border.color: modelData.active ? Theme.accent : Theme.border
                            opacity: ov.drag && ov.drag.id === modelData.id ? 0.4 : 1
                            FIcon { x: 10; anchors.verticalCenter: parent.verticalCenter; size: 16
                                    name: modelData.iconFile ? modelData.iconFile : "app-" + modelData.icon }
                            Text { id: ct; x: 32; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, ov.cardW - 44)
                                   text: modelData.title; elide: Text.ElideRight; color: Theme.text
                                   font.family: Theme.font; font.pixelSize: 12 }
                            MouseArea {
                                id: cma; anchors.fill: parent; hoverEnabled: true
                                property point start
                                property bool moved: false
                                onPressed: (m) => { start = Qt.point(m.x, m.y); moved = false }
                                onPositionChanged: (m) => {
                                    if (!pressed) return
                                    if (!moved && Math.abs(m.x - start.x) + Math.abs(m.y - start.y) < 8) return
                                    moved = true
                                    ov.drag = modelData
                                    var p = mapToItem(ov, m.x, m.y)
                                    ghost.x = p.x - ghost.width / 2; ghost.y = p.y - ghost.height / 2
                                    ov.hover = ov.deskAt(p.x, p.y)
                                }
                                onReleased: (m) => {
                                    if (moved) {
                                        var p = mapToItem(ov, m.x, m.y)
                                        var d = ov.deskAt(p.x, p.y)
                                        if (d >= 0 && d !== col.desk) shell.moveWindowToDesktop(modelData.id, d)
                                    }
                                    ov.drag = null; ov.hover = -1
                                }
                                onClicked: if (!moved) shell.activateWindow(modelData.id)
                            }
                        }
                    }
                }
            }
        }
    }
    function deskAt(x, y) {
        for (var i = 0; i < rep.count; i++) {
            var c = rep.itemAt(i)
            var p = c.mapToItem(ov, 0, 0)
            if (x >= p.x && x <= p.x + c.width && y >= p.y && y <= p.y + c.height) return i
        }
        return -1
    }

    // húzás közben az ablak „szelleme” a mutatónál
    Rectangle {
        id: ghost
        visible: !!ov.drag
        width: gt.implicitWidth + 44; height: 32; radius: 16; z: 20
        color: Theme.selected; border.color: Theme.accent
        FIcon { x: 10; anchors.verticalCenter: parent.verticalCenter; size: 16
                name: ov.drag ? (ov.drag.iconFile ? ov.drag.iconFile : "app-" + ov.drag.icon) : "app-app" }
        Text { id: gt; x: 32; anchors.verticalCenter: parent.verticalCenter; text: ov.drag ? ov.drag.title : ""
               color: Theme.text; font.family: Theme.font; font.pixelSize: 12 }
    }

    // a minden asztalon látszó ablakok (pl. rögzítettek)
    Text {
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 30
        visible: shell.windows.some(w => w.desktop < 0)
        text: "Minden asztalon: " + shell.windows.filter(w => w.desktop < 0).map(w => w.title).join(", ")
        color: Theme.dim; font.family: Theme.font; font.pixelSize: 12; width: Math.min(implicitWidth, parent.width - 80); elide: Text.ElideRight
    }
}
