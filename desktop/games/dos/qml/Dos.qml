// Fúzió — DOS-játékok: Norton Commander-szerű felület. Bal panel: a játékok (~/DOS-játékok), jobb panel: a
// fájlok (Letöltések, Tárhely, pendrive). A Tab nem kell semmihez: panelváltás ← / → nyíllal vagy kattintással.
import QtQuick
import QtQuick.Controls
import FusionUI

FWindow {
    id: win
    width: 1120; height: 720
    minimumWidth: 820; minimumHeight: 480
    visible: true
    title: "DOS-játékok"
    color: "black"

    // a Norton Commander színei (CGA/EGA-paletta)
    readonly property color cBlue: "#0000aa"
    readonly property color cCyan: "#00aaaa"
    readonly property color cLCyan: "#55ffff"
    readonly property color cWhite: "#ffffff"
    readonly property color cGray: "#aaaaaa"
    readonly property color cYellow: "#ffff55"
    readonly property color cMagenta: "#ff55ff"
    readonly property color cRed: "#ff5555"
    readonly property string mono: "DejaVu Sans Mono"
    readonly property int fs: 15

    property string active: "left"
    property var gameList: []
    property var rightDir: ({ path: startRight, entries: [] })
    property string rightPath: rightDir.path
    property string msg: dos.hasDosbox ? "Enter: indítás · F5: telepítés a jobb panelről · ← →: panelváltás · F1: súgó"
                                       : "A DOSBox nincs a gépen — a Fúzió rendszerképében benne kell lennie (dosbox)"
    property bool msgErr: !dos.hasDosbox
    property bool busy: false

    function say(t, err) { msg = t; msgErr = !!err }
    function reloadGames(selectPath) {
        var keep = selectPath || (gameList.length && leftPanel.current >= 0 && leftPanel.current < gameList.length
                                  ? gameList[leftPanel.current].path : "")
        gameList = dos.games()
        var i = 0
        for (var k = 0; k < gameList.length; k++) if (gameList[k].path === keep) i = k
        leftPanel.current = Math.min(i, Math.max(0, gameList.length - 1))
    }
    function openRight(path, selectName) {
        rightDir = dos.listDir(path)
        var i = 0
        for (var k = 0; k < rightDir.entries.length; k++) if (rightDir.entries[k].name === selectName) i = k
        rightPanel.current = i
    }
    function leftItem() { return gameList.length ? gameList[leftPanel.current] : null }
    function rightItem() { return rightDir.entries.length ? rightDir.entries[rightPanel.current] : null }
    function fmtSize(n) {
        if (n >= 1073741824) return (n / 1073741824).toFixed(1) + "G"
        if (n >= 10485760) return Math.round(n / 1048576) + "M"
        if (n >= 1000000) return Math.round(n / 1024) + "K"
        return "" + n
    }
    function fmtDate(t) {
        if (!t) return ""
        var d = new Date(t * 1000)
        function p(x) { return (x < 10 ? "0" : "") + x }
        return d.getFullYear() + "." + p(d.getMonth() + 1) + "." + p(d.getDate()) + " " + p(d.getHours()) + ":" + p(d.getMinutes())
    }
    function focusMain() { keys.forceActiveFocus() }

    // ---- a műveletek ----
    function activate() {
        if (active === "left") {
            var g = leftItem()
            if (!g) { say("Még nincs játék. A jobb panelen válassz egy .zip-et vagy mappát, és F5: telepítés.", false); return }
            if (!g.exe) { openSettings(g.path); return }
            dos.run(g.path, false)
        } else {
            var e = rightItem()
            if (!e) return
            if (e.kind === "up") openRight(e.path, rightDir.path.split("/").pop())
            else if (e.kind === "dir") openRight(e.path, "")
            else if (e.kind === "run") dos.run(e.path, false)
            else if (e.kind === "archive") installItem()
            else say(e.name + ": nem DOS-program és nem tömörítvény", true)
        }
    }
    function installItem() {
        var e = rightItem()
        if (!e || e.kind === "up") return
        if (e.kind !== "archive" && e.kind !== "dir") { say("Csak tömörítvény (.zip, .7z, .tar.gz) vagy mappa telepíthető", true); return }
        if (busy) return
        busy = true
        say("Telepítés: " + e.name + " …", false)
        dos.install(e.path)
    }
    function setupGame() {
        var g = leftItem()
        if (!g) return
        var info = dos.gameInfo(g.path)
        if (!info.setup) { say(g.title + ": nincs hangbeállító (SETUP, SOUND, INSTALL) a mappájában", true); return }
        dos.run(g.path, true)
    }
    function openSettings(path) { settingsDlg.load(dos.gameInfo(path)); settingsDlg.open() }
    function askDelete() {
        var g = leftItem()
        if (!g) return
        confirmDlg.path = g.path; confirmDlg.text = "Törlöd a(z) „" + g.title + "” játékot?\n(a mentései is a lomtárba kerülnek)"
        confirmDlg.open()
    }
    function openFolder() {
        if (active === "left") { var g = leftItem(); dos.openFolder(g ? g.path : dos.library) }
        else dos.openFolder(rightDir.path)
    }

    Connections {
        target: dos
        function onMessage(text, isErr) { win.say(text, isErr) }
        function onChanged() { win.reloadGames("") }
        function onInstallDone(ok, text, path) {
            win.busy = false
            win.say(text, !ok)
            if (ok) { win.reloadGames(path); win.active = "left"; win.openRight(win.rightDir.path, rightItem() ? rightItem().name : "") }
        }
    }
    Component.onCompleted: { reloadGames(""); openRight(startRight, ""); focusMain(); raise(); requestActivate() }

    // ---- billentyűk (a Tab nem kell) ----
    Item {
        id: keys
        anchors.fill: parent
        focus: true
        Keys.onPressed: function(ev) {
            var p = win.active === "left" ? leftPanel : rightPanel
            var n = win.active === "left" ? win.gameList.length : win.rightDir.entries.length
            var alt = ev.modifiers & Qt.AltModifier
            var ctrl = ev.modifiers & Qt.ControlModifier
            var page = Math.max(1, p.rows - 1)
            switch (ev.key) {
            case Qt.Key_Up: p.current = Math.max(0, p.current - 1); break
            case Qt.Key_Down: p.current = Math.min(n - 1, p.current + 1); break
            case Qt.Key_PageUp: p.current = Math.max(0, p.current - page); break
            case Qt.Key_PageDown: p.current = Math.min(n - 1, p.current + page); break
            case Qt.Key_Home: p.current = 0; break
            case Qt.Key_End: p.current = Math.max(0, n - 1); break
            case Qt.Key_Left: win.active = "left"; break
            case Qt.Key_Right: win.active = "right"; break
            case Qt.Key_Return: case Qt.Key_Enter: win.activate(); break
            case Qt.Key_Backspace:
                if (win.active === "right" && win.rightDir.path !== "/")
                    win.openRight(win.rightDir.path.substring(0, win.rightDir.path.lastIndexOf("/")) || "/", win.rightDir.path.split("/").pop())
                break
            case Qt.Key_F1: if (alt) placesDlg.openFor(); else helpDlg.open(); break
            case Qt.Key_F2: if (alt) placesDlg.openFor(); else if (win.active === "left") win.setupGame(); break
            case Qt.Key_F3: win.openFolder(); break
            case Qt.Key_F4: if (win.active === "left" && win.leftItem()) win.openSettings(win.leftItem().path); break
            case Qt.Key_F5: if (win.active === "right") win.installItem(); break
            case Qt.Key_F6: if (win.active === "left" && win.leftItem()) renameDlg.openFor(win.leftItem()); break
            case Qt.Key_F8: case Qt.Key_Delete: if (win.active === "left") win.askDelete(); break
            case Qt.Key_F9: placesDlg.openFor(); break
            case Qt.Key_F10: Qt.quit(); break
            case Qt.Key_R: if (ctrl) { win.reloadGames(""); win.openRight(win.rightDir.path, win.rightItem() ? win.rightItem().name : "") } else return
                break
            default: return
            }
            ev.accepted = true
        }
    }

    // ---- felső sor ----
    Rectangle {
        id: top
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        height: 24; color: win.cCyan
        Row {
            anchors.verticalCenter: parent.verticalCenter; x: 10; spacing: 26
            Repeater {
                model: [["Játékaim", function() { win.active = "left" }], ["Fájlok", function() { win.active = "right" }],
                        ["Meghajtó", function() { placesDlg.openFor() }], ["Súgó", function() { helpDlg.open() }]]
                Text {
                    text: modelData[0]; color: "black"; font.family: win.mono; font.pixelSize: win.fs
                    MouseArea { anchors.fill: parent; onClicked: { modelData[1](); win.focusMain() } }
                }
            }
        }
        Text {
            anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
            text: dos.running ? "FUT: " + dos.runningTitle : "Fúzió DOS-játékok"
            color: dos.running ? "#000080" : "black"; font.bold: dos.running
            font.family: win.mono; font.pixelSize: win.fs
        }
    }

    // ---- a két panel ----
    Row {
        id: panels
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: top.bottom; anchors.bottom: cmdLine.top
        NcPanel {
            id: leftPanel
            width: panels.width / 2; height: panels.height
            side: "left"
            heading: " Játékaim "
            model: win.gameList
            emptyText: "Még nincs játék.\n\nA jobb panelen keresd meg a letöltött\n.zip-et vagy a játék mappáját,\nés nyomd meg az F5-öt."
            status: {
                var g = win.leftItem()
                if (!g) return dos.library
                return g.exe ? (g.exe.toUpperCase() + (g.played ? "  · utoljára: " + win.fmtDate(g.played) : ""))
                             : "nincs indító — F4: beállítás"
            }
        }
        NcPanel {
            id: rightPanel
            width: panels.width - leftPanel.width; height: panels.height
            side: "right"
            heading: " " + win.rightDir.path + " "
            model: win.rightDir.entries
            emptyText: "üres mappa"
            status: {
                var e = win.rightItem()
                if (!e) return ""
                if (e.kind === "up") return "feljebb (Backspace)"
                if (e.kind === "dir") return e.name + "  · mappa — F5: telepítés játékként"
                if (e.kind === "archive") return e.name + "  · " + win.fmtSize(e.size) + " — Enter / F5: telepítés"
                if (e.kind === "run") return e.name + "  · Enter: indítás innen"
                return e.name + "  · " + win.fmtSize(e.size)
            }
        }
    }

    // ---- „parancssor”: az üzenetek ----
    Rectangle {
        id: cmdLine
        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: fkeys.top
        height: 26; color: "black"
        Text {
            anchors.fill: parent; anchors.leftMargin: 8; verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            textFormat: Text.PlainText
            text: "C:\\FUZIO>" + (win.busy ? "▒ " : " ") + win.msg
            color: win.msgErr ? win.cRed : win.cGray
            font.family: win.mono; font.pixelSize: win.fs
        }
    }

    // ---- funkcióbillentyűk ----
    Row {
        id: fkeys
        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
        height: 26
        property var labels: win.active === "left"
            ? ["Súgó", "Hang", "Mappa", "Beáll.", "", "Átnev.", "", "Töröl", "Meghajtó", "Kilép"]
            : ["Súgó", "", "Mappa", "", "Telepít", "", "", "", "Meghajtó", "Kilép"]
        Repeater {
            model: 10
            Row {
                width: fkeys.width / 10; height: fkeys.height
                Rectangle {
                    width: numT.implicitWidth + 6; height: parent.height; color: "black"
                    Text { id: numT; anchors.centerIn: parent; text: "" + (index + 1); color: win.cWhite
                           font.family: win.mono; font.pixelSize: win.fs }
                }
                Rectangle {
                    width: parent.width - numT.implicitWidth - 8; height: parent.height; color: win.cCyan
                    Text { anchors.fill: parent; anchors.leftMargin: 2; verticalAlignment: Text.AlignVCenter; clip: true
                           text: fkeys.labels[index]; color: "black"; font.family: win.mono; font.pixelSize: win.fs }
                }
                MouseArea {
                    x: 0; y: 0; width: parent.width; height: parent.height
                    enabled: fkeys.labels[index] !== ""
                    onClicked: {
                        win.focusMain()
                        var k = [Qt.Key_F1, Qt.Key_F2, Qt.Key_F3, Qt.Key_F4, Qt.Key_F5, Qt.Key_F6, Qt.Key_F7, Qt.Key_F8, Qt.Key_F9, Qt.Key_F10][index]
                        switch (k) {
                        case Qt.Key_F1: helpDlg.open(); break
                        case Qt.Key_F2: win.setupGame(); break
                        case Qt.Key_F3: win.openFolder(); break
                        case Qt.Key_F4: if (win.leftItem()) win.openSettings(win.leftItem().path); break
                        case Qt.Key_F5: win.installItem(); break
                        case Qt.Key_F6: if (win.leftItem()) renameDlg.openFor(win.leftItem()); break
                        case Qt.Key_F8: win.askDelete(); break
                        case Qt.Key_F9: placesDlg.openFor(); break
                        case Qt.Key_F10: Qt.quit(); break
                        }
                    }
                }
            }
        }
    }

    // ================= alkotóelemek =================

    // egy panel kettős kerettel, oszlopfejjel, alul az állapotsorral
    component NcPanel: Rectangle {
        id: pnl
        property string side: "left"
        property string heading: ""
        property var model: []
        property int current: 0
        property string status: ""
        property string emptyText: ""
        readonly property bool isActive: win.active === side
        readonly property int rowH: 20
        readonly property int rows: Math.max(1, Math.floor(list.height / rowH))
        color: win.cBlue
        onCurrentChanged: list.positionViewAtIndex(current, ListView.Contain)

        Rectangle { anchors.fill: parent; anchors.margins: 3; color: "transparent"; border.color: win.cLCyan; border.width: 1 }
        Rectangle { anchors.fill: parent; anchors.margins: 6; color: "transparent"; border.color: win.cLCyan; border.width: 1 }
        // a fejléc: a mappa (aktív panelen kiemelve)
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter; y: 0
            width: Math.min(headT.implicitWidth, pnl.width - 40); height: 16
            color: pnl.isActive ? win.cCyan : win.cBlue
            Text { id: headT; anchors.fill: parent; text: pnl.heading; elide: Text.ElideLeft
                   color: pnl.isActive ? "black" : win.cWhite; font.family: win.mono; font.pixelSize: win.fs - 1 }
        }
        // oszlopfej
        Item {
            id: hdr
            x: 10; y: 12; width: pnl.width - 20; height: 20
            Text { x: 4; text: pnl.side === "left" ? "Játék" : "Név"; color: win.cYellow; font.family: win.mono; font.pixelSize: win.fs }
            Text { x: parent.width - 260; width: 90; horizontalAlignment: Text.AlignRight; text: pnl.side === "left" ? "" : "Méret"
                   color: win.cYellow; font.family: win.mono; font.pixelSize: win.fs }
            Text { x: parent.width - 160; text: pnl.side === "left" ? "Indító" : "Dátum"; color: win.cYellow
                   font.family: win.mono; font.pixelSize: win.fs }
        }
        Rectangle { visible: pnl.side !== "left"; x: hdr.x + hdr.width - 266; y: 12; width: 1; height: list.y + list.height - 12; color: win.cLCyan }
        Rectangle { x: hdr.x + hdr.width - 166; y: 12; width: 1; height: list.y + list.height - 12; color: win.cLCyan }

        ListView {
            id: list
            x: 10; y: hdr.y + hdr.height; width: pnl.width - 20
            height: pnl.height - y - 34
            clip: true
            model: pnl.model
            currentIndex: pnl.current
            boundsBehavior: Flickable.StopAtBounds
            delegate: Rectangle {
                width: list.width; height: pnl.rowH
                readonly property bool sel: index === pnl.current && pnl.isActive
                color: sel ? win.cCyan : "transparent"
                readonly property color fg: sel ? "black"
                    : pnl.side === "left" ? (modelData.exe ? win.cWhite : win.cLCyan)
                    : modelData.kind === "dir" || modelData.kind === "up" ? win.cWhite
                    : modelData.kind === "run" ? win.cYellow
                    : modelData.kind === "archive" ? win.cMagenta
                    : win.cLCyan
                Text {
                    x: 4; width: parent.width - (pnl.side === "left" ? 174 : 274); elide: Text.ElideRight; color: parent.fg
                    font.family: win.mono; font.pixelSize: win.fs
                    font.bold: pnl.side === "left" ? !!modelData.exe : (modelData.kind === "dir" || modelData.kind === "run")
                    text: pnl.side === "left" ? modelData.title
                        : (modelData.kind === "dir" || modelData.kind === "up") ? modelData.name.toUpperCase() + "/" : modelData.name
                }
                Text {
                    x: parent.width - 260; width: 90; horizontalAlignment: Text.AlignRight; color: parent.fg
                    font.family: win.mono; font.pixelSize: win.fs
                    text: pnl.side === "left" ? "" : modelData.kind === "up" ? "FELJEBB" : modelData.kind === "dir" ? "MAPPA" : win.fmtSize(modelData.size)
                }
                Text {
                    x: parent.width - 160; width: 156; elide: Text.ElideRight; color: parent.fg
                    font.family: win.mono; font.pixelSize: win.fs
                    text: pnl.side === "left" ? (modelData.exe ? modelData.exe.split("/").pop().toUpperCase() : "—") : win.fmtDate(modelData.mtime)
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: { win.active = pnl.side; pnl.current = index; win.focusMain() }
                    onDoubleClicked: { win.active = pnl.side; pnl.current = index; win.focusMain(); win.activate() }
                }
            }
            WheelHandler { onWheel: function(ev) { pnl.current = Math.max(0, Math.min(pnl.model.length - 1, pnl.current - Math.sign(ev.angleDelta.y) * 3)) } }
        }
        Text {
            visible: pnl.model.length === 0
            anchors.centerIn: list; horizontalAlignment: Text.AlignHCenter
            text: pnl.emptyText; color: win.cLCyan; font.family: win.mono; font.pixelSize: win.fs
        }
        MouseArea { anchors.fill: list; z: -1; onClicked: { win.active = pnl.side; win.focusMain() } }
        // állapotsor
        Rectangle { x: 6; y: pnl.height - 30; width: pnl.width - 12; height: 1; color: win.cLCyan }
        Text {
            x: 12; y: pnl.height - 26; width: pnl.width - 24; height: 18; elide: Text.ElideMiddle
            text: pnl.status; color: win.cWhite; font.family: win.mono; font.pixelSize: win.fs - 1
        }
    }

    // NC-stílusú (szürke) párbeszédablak
    component NcDialog: Popup {
        id: dlg
        property string heading: ""
        default property alias body: inner.data
        modal: true; focus: true
        anchors.centerIn: Overlay.overlay
        padding: 0
        closePolicy: Popup.CloseOnEscape
        Overlay.modal: Rectangle { color: "#60000000" }
        onClosed: win.focusMain()
        background: Rectangle {
            color: win.cGray
            Rectangle { anchors.fill: parent; anchors.margins: 5; color: "transparent"; border.color: "black" }
            Rectangle { anchors.fill: parent; anchors.margins: 8; color: "transparent"; border.color: "black" }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter; y: 0; height: 16; width: hT.implicitWidth + 8; color: win.cGray
                Text { id: hT; anchors.centerIn: parent; text: " " + dlg.heading + " "; color: "black"; font.family: win.mono; font.pixelSize: win.fs }
            }
        }
        contentItem: Item {
            implicitWidth: inner.childrenRect.width + 48
            implicitHeight: inner.childrenRect.height + 44
            Item { id: inner; x: 24; y: 24; width: parent.width - 48; height: parent.height - 44 }
        }
    }

    component NcButton: Rectangle {
        property string label: ""
        property bool def: false
        signal clicked()
        width: bT.implicitWidth + 4; height: 20
        color: def ? win.cCyan : win.cGray
        Text { id: bT; anchors.centerIn: parent; text: "[ " + parent.label + " ]"; color: "black"; font.family: win.mono; font.pixelSize: win.fs }
        MouseArea { anchors.fill: parent; onClicked: parent.clicked() }
    }

    component NcText: Text { color: "black"; font.family: win.mono; font.pixelSize: win.fs }

    component NcField: TextField {
        width: 360; height: 22; padding: 2; leftPadding: 4
        color: "black"; font.family: win.mono; font.pixelSize: win.fs
        selectByMouse: true
        background: Rectangle { color: parent.activeFocus ? win.cCyan : "#55aaaa" }
    }

    // ---- súgó ----
    NcDialog {
        id: helpDlg
        heading: "Súgó"
        onOpened: helpCol.forceActiveFocus()
        Column {
            id: helpCol
            spacing: 2
            focus: true
            Keys.onPressed: function(ev) { helpDlg.close(); ev.accepted = true }
            Repeater {
                model: [
                    "Bal panel: a játékaid. Jobb panel: a fájlok (Letöltések, Tárhely, pendrive).",
                    "",
                    "Enter        a játék indítása / mappa megnyitása / tömörítvény telepítése",
                    "← →          panelváltás (a Tab nem kell semmihez)",
                    "Backspace    feljebb a jobb panelen",
                    "F2           hangbeállító (SETUP / SOUND) — Sound Blaster 16: A220 I7 D1 H5",
                    "F3           a mappa megnyitása a Fájlkezelőben",
                    "F4           a játék beállítása: indító, sebesség, teljes képernyő",
                    "F5           telepítés: a .zip / .7z / mappa a Játékaim közé",
                    "F6           átnevezés         F8 / Del   törlés (a lomtárba)",
                    "F9, Alt+F1/F2  meghajtó: Letöltések, Tárhely, pendrive",
                    "F10          kilépés            Ctrl+R      frissítés",
                    "",
                    "Játék közben:  Alt+Enter ablak / teljes képernyő,  Ctrl+F10 az egér elengedése,",
                    "               Ctrl+F9 azonnali kilépés (mentés nélkül!)",
                    "Ha túl gyors vagy lassú: F4 → Sebesség.  CD-kép (.cue / .iso) a mappában: D: meghajtó."
                ]
                NcText { text: modelData }
            }
            Item { width: 1; height: 8 }
            NcButton { label: "Rendben"; def: true; anchors.horizontalCenter: parent.horizontalCenter; onClicked: helpDlg.close() }
        }
    }

    // ---- meghajtóválasztó ----
    NcDialog {
        id: placesDlg
        heading: "Meghajtó"
        property var items: []
        property int cur: 0
        function openFor() { items = dos.places(); cur = 0; open() }
        onOpened: plCol.forceActiveFocus()
        function choose(i) { var it = items[i]; close(); win.active = "right"; win.openRight(it.path, "") }
        Column {
            id: plCol
            spacing: 0; focus: true
            Keys.onPressed: function(ev) {
                if (ev.key === Qt.Key_Up) placesDlg.cur = Math.max(0, placesDlg.cur - 1)
                else if (ev.key === Qt.Key_Down) placesDlg.cur = Math.min(placesDlg.items.length - 1, placesDlg.cur + 1)
                else if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) placesDlg.choose(placesDlg.cur)
                else {
                    for (var i = 0; i < placesDlg.items.length; i++)
                        if (placesDlg.items[i].key && ev.text.toUpperCase() === placesDlg.items[i].key) { placesDlg.choose(i); break }
                }
                ev.accepted = true
            }
            Repeater {
                model: placesDlg.items
                Rectangle {
                    width: 420; height: 22; color: index === placesDlg.cur ? win.cCyan : "transparent"
                    NcText { x: 6; anchors.verticalCenter: parent.verticalCenter
                             text: (modelData.key ? modelData.key + "  " : "   ") + modelData.name }
                    MouseArea { anchors.fill: parent; onClicked: placesDlg.choose(index) }
                }
            }
        }
    }

    // ---- törlés ----
    NcDialog {
        id: confirmDlg
        heading: "Törlés"
        property string path: ""
        property string text: ""
        onOpened: cfCol.forceActiveFocus()
        function yes() {
            var err = dos.remove(path); close()
            win.say(err ? "Nem sikerült: " + err : "A lomtárba került (a Fájlkezelőből visszaállítható).", !!err)
        }
        Column {
            id: cfCol
            spacing: 10; focus: true
            Keys.onReturnPressed: confirmDlg.yes()
            Keys.onEnterPressed: confirmDlg.yes()
            NcText { text: confirmDlg.text; horizontalAlignment: Text.AlignHCenter }
            Row {
                spacing: 16; anchors.horizontalCenter: parent.horizontalCenter
                NcButton { label: "Törlés"; def: true; onClicked: confirmDlg.yes() }
                NcButton { label: "Mégse"; onClicked: confirmDlg.close() }
            }
        }
    }

    // ---- átnevezés ----
    NcDialog {
        id: renameDlg
        heading: "Átnevezés"
        property var info: ({})
        function openFor(g) { info = dos.gameInfo(g.path); rnField.text = info.title; open() }
        onOpened: { rnField.forceActiveFocus(); rnField.selectAll() }
        function save() {
            var err = dos.saveSettings(info.path, rnField.text, info.exe, info.args, info.cycles, info.fullscreen)
            close(); if (err) win.say("Nem sikerült: " + err, true)
        }
        Column {
            spacing: 10
            NcText { text: "A játék neve a listában:" }
            NcField { id: rnField; Keys.onReturnPressed: renameDlg.save(); Keys.onEnterPressed: renameDlg.save() }
            Row {
                spacing: 16; anchors.horizontalCenter: parent.horizontalCenter
                NcButton { label: "Mentés"; def: true; onClicked: renameDlg.save() }
                NcButton { label: "Mégse"; onClicked: renameDlg.close() }
            }
        }
    }

    // ---- a játék beállítása (↑ ↓ a sorok között, ← → a választható értékek) ----
    NcDialog {
        id: settingsDlg
        heading: "A játék beállítása"
        property var info: ({ runnables: [] })
        property int row: 0
        property int exeIdx: 0
        property int cycIdx: 0
        property bool full: true
        readonly property var cycles: ["auto", "max", "3000", "8000", "20000", "50000"]
        readonly property var cycNames: ["automatikus", "a lehető leggyorsabb", "3000 (286-os gép)", "8000 (386-os gép)",
                                         "20000 (486-os gép)", "50000 (Pentium)"]
        function load(i) {
            info = i
            stTitle.text = i.title; stArgs.text = i.args
            exeIdx = Math.max(0, i.runnables.indexOf(i.exe)); cycIdx = Math.max(0, cycles.indexOf(i.cycles)); full = i.fullscreen
            row = i.exe ? 0 : 1
        }
        onOpened: focusRow()
        onRowChanged: focusRow()
        function focusRow() { if (row === 0) stTitle.forceActiveFocus(); else if (row === 2) stArgs.forceActiveFocus(); else stKeys.forceActiveFocus() }
        function step(d) {
            if (row === 1 && info.runnables.length) exeIdx = (exeIdx + d + info.runnables.length) % info.runnables.length
            else if (row === 3) cycIdx = (cycIdx + d + cycles.length) % cycles.length
            else if (row === 4) full = !full
        }
        function save() {
            var exe = info.runnables.length ? info.runnables[exeIdx] : ""
            var err = dos.saveSettings(info.path, stTitle.text, exe, stArgs.text, cycles[cycIdx], full)
            close()
            win.say(err ? "Nem sikerült menteni: " + err : "Elmentve: " + stTitle.text, !!err)
        }
        function nav(ev) {
            if (ev.key === Qt.Key_Up) { row = (row + 4) % 5; ev.accepted = true }
            else if (ev.key === Qt.Key_Down) { row = (row + 1) % 5; ev.accepted = true }
            else if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) { save(); ev.accepted = true }
        }
        Item { id: stKeys; focus: false
               Keys.onPressed: function(ev) {
                   if (ev.key === Qt.Key_Left) { settingsDlg.step(-1); ev.accepted = true }
                   else if (ev.key === Qt.Key_Right || ev.key === Qt.Key_Space) { settingsDlg.step(1); ev.accepted = true }
                   else settingsDlg.nav(ev)
               } }
        Column {
            spacing: 6
            Row {
                spacing: 8
                NcText { width: 150; text: "Név:" }
                NcField { id: stTitle; Keys.onPressed: function(ev) { settingsDlg.nav(ev) }
                          onActiveFocusChanged: if (activeFocus) settingsDlg.row = 0 }
            }
            Row {
                spacing: 8
                NcText { width: 150; text: "Indító:" }
                Rectangle {
                    width: 360; height: 22; color: settingsDlg.row === 1 ? win.cCyan : "#55aaaa"
                    NcText { anchors.centerIn: parent
                             text: settingsDlg.info.runnables.length ? "◄ " + settingsDlg.info.runnables[settingsDlg.exeIdx] + " ►" : "nincs indítható program" }
                    MouseArea { anchors.fill: parent; onClicked: { settingsDlg.row = 1; settingsDlg.step(1) } }
                }
            }
            Row {
                spacing: 8
                NcText { width: 150; text: "Paraméterek:" }
                NcField { id: stArgs; Keys.onPressed: function(ev) { settingsDlg.nav(ev) }
                          onActiveFocusChanged: if (activeFocus) settingsDlg.row = 2 }
            }
            Row {
                spacing: 8
                NcText { width: 150; text: "Sebesség:" }
                Rectangle {
                    width: 360; height: 22; color: settingsDlg.row === 3 ? win.cCyan : "#55aaaa"
                    NcText { anchors.centerIn: parent; text: "◄ " + settingsDlg.cycNames[settingsDlg.cycIdx] + " ►" }
                    MouseArea { anchors.fill: parent; onClicked: { settingsDlg.row = 3; settingsDlg.step(1) } }
                }
            }
            Row {
                spacing: 8
                NcText { width: 150; text: "Teljes képernyő:" }
                Rectangle {
                    width: 360; height: 22; color: settingsDlg.row === 4 ? win.cCyan : "#55aaaa"
                    NcText { anchors.centerIn: parent; text: settingsDlg.full ? "[x] igen (Alt+Enter: váltás)" : "[ ] nem, ablakban" }
                    MouseArea { anchors.fill: parent; onClicked: { settingsDlg.row = 4; settingsDlg.step(1) } }
                }
            }
            NcText { text: settingsDlg.info.cd ? "CD-kép: " + settingsDlg.info.cd + " (D:)" : " "; color: "#000080" }
            NcText { text: "↑ ↓ sorok,  ← → / Szóköz érték,  Enter mentés,  Esc mégse"; font.pixelSize: win.fs - 2 }
            Row {
                spacing: 16; anchors.horizontalCenter: parent.horizontalCenter
                NcButton { label: "Mentés"; def: true; onClicked: settingsDlg.save() }
                NcButton { label: "Mégse"; onClicked: settingsDlg.close() }
            }
        }
    }
}
