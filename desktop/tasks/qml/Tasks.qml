// Fúzió — Feladatkezelő (Ctrl+Alt+Del): futó programok, „nem válaszol”, bezárás; folyamatok;
// 0.0.90: Teljesítmény — rendszerfigyelő grafikonokkal (processzor, memória, lemez, hálózat, hőmérséklet; utolsó 60 mp)
import QtQuick
import QtQuick.Controls
import FusionUI

FWindow {
    id: win
    width: 820; height: 560
    minimumWidth: 640; minimumHeight: 420
    visible: true
    title: "Feladatkezelő"
    property int tab: startTab             // 0: Programok, 1: Folyamatok, 2: Teljesítmény
    readonly property var pf: tasks.perf || ({})
    readonly property var hist: pf.hist || ({})
    function rate(b) {
        if (b >= 1048576) return (b / 1048576).toFixed(1).replace(".", ",") + " MB/s"
        if (b >= 1024) return Math.round(b / 1024) + " kB/s"
        return b + " B/s"
    }
    // vonalas grafikon az utolsó 60 mérésből (egy vagy két sor; a második szaggatás nélkül, halványabban)
    component Graph: Canvas {
        id: gr
        property var a: []
        property var b: []
        property real maxv: 100            // 0: önálló skála (a legnagyobb értékhez)
        property color ca: Theme.accent
        property color cb: Theme.ok
        onAChanged: requestPaint()
        onBChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            var w = width, h = height
            ctx.strokeStyle = Qt.rgba(1, 1, 1, 0.07); ctx.lineWidth = 1
            for (var g = 1; g < 4; g++) { ctx.beginPath(); ctx.moveTo(0, Math.round(h * g / 4) + 0.5); ctx.lineTo(w, Math.round(h * g / 4) + 0.5); ctx.stroke() }
            var m = gr.maxv > 0 ? gr.maxv : Math.max(1, Math.max.apply(null, (gr.a || []).concat(gr.b || [0]))) * 1.15
            function line(d, col, fill) {
                if (!d || d.length < 2) return
                var step = w / 59, x0 = w - (d.length - 1) * step
                ctx.beginPath()
                for (var i = 0; i < d.length; i++) {
                    var x = x0 + i * step, y = h - Math.min(1, d[i] / m) * (h - 2) - 1
                    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                }
                ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke()
                if (fill) {
                    ctx.lineTo(w, h); ctx.lineTo(x0, h); ctx.closePath()
                    ctx.fillStyle = Qt.rgba(col.r, col.g, col.b, 0.18); ctx.fill()
                }
            }
            line(gr.a, gr.ca, true)
            line(gr.b, gr.cb, false)
        }
    }
    component PerfCard: Rectangle {
        id: pc
        property string title: ""
        property string value: ""
        property string sub: ""
        default property alias content: body.data
        radius: Theme.radius + 2; color: Theme.panel; border.color: Theme.border
        Text { x: 12; y: 8; text: pc.title; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11; font.bold: true }
        Text { anchors.right: parent.right; anchors.rightMargin: 12; y: 6; text: pc.value; color: Theme.text
               font.family: Theme.font; font.pixelSize: 15; font.bold: true }
        Text { x: 12; y: 26; width: parent.width - 24; text: pc.sub; color: Theme.dim; elide: Text.ElideRight
               font.family: Theme.font; font.pixelSize: 11 }
        Item { id: body; x: 10; y: 46; width: parent.width - 20; height: parent.height - 56 }
    }
    property string selKey: ""
    property int selPid: 0
    property string msg: ""
    property bool msgErr: false
    readonly property var progs: tasks.programs || []
    readonly property var procs: tasks.processes || []
    readonly property var sel: progs.find(g => g.key === selKey) || null
    readonly property int hungCount: progs.filter(g => g.status === "hung").length

    Component.onCompleted: { raise(); requestActivate() }
    Shortcut { sequence: "Esc"; onActivated: confirmDlg.visible ? confirmDlg.close() : win.close() }
    Shortcut { sequence: "Ctrl+Tab"; onActivated: win.tab = (win.tab + 1) % 3 }
    Connections {
        target: tasks
        function onMessage(text, isErr) {
            if (text.indexOf("__raise__") === 0) { if (text === "__raise__2") win.tab = 2
                                                   win.show(); win.raise(); win.requestActivate(); return }
            win.msg = text; win.msgErr = isErr; msgTimer.restart()
        }
    }
    Timer { id: msgTimer; interval: 6000; onTriggered: win.msg = "" }

    // a kijelölés maradjon érvényes; ha nincs, az első „nem válaszol” program
    onProgsChanged: if (!sel) selKey = (progs.find(g => g.status === "hung") || progs[0] || { key: "" }).key

    Column {
        anchors.fill: parent
        // --- összegzés ---
        Rectangle {
            width: parent.width; height: 54; color: Theme.panel
            Row {
                x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 28
                Repeater {
                    model: [["Processzor", (tasks.summary.cpu || 0) + " %"], ["Memória", tasks.summary.memText || ""],
                            ["Futó programok", win.progs.length + (win.hungCount ? "  (" + win.hungCount + " nem válaszol)" : "")]]
                    Column {
                        Text { text: modelData[0]; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
                        Text { text: modelData[1]; color: index === 2 && win.hungCount ? Theme.danger : Theme.text
                               font.family: Theme.font; font.pixelSize: 15; font.bold: true }
                    }
                }
                Text { anchors.verticalCenter: parent.verticalCenter; text: tasks.summary.memDetail || ""
                       color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
            }
        }
        // --- fülek ---
        Row {
            x: 12; height: 40; spacing: 4
            Repeater {
                model: ["Programok", "Folyamatok", "Teljesítmény"]
                Rectangle {
                    width: 130; height: 32; y: 6; radius: 3
                    color: win.tab === index ? Theme.selected : (tma.containsMouse ? Theme.panel : "transparent")
                    Text { anchors.centerIn: parent; text: modelData; color: Theme.text; font.family: Theme.font; font.pixelSize: 13
                           font.bold: win.tab === index }
                    MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true; onClicked: win.tab = index }
                }
            }
        }
        // --- programok ---
        Rectangle {
            visible: win.tab === 0
            width: parent.width - 24; x: 12; height: win.height - 54 - 40 - 64
            color: Theme.base; border.color: Theme.border
            ListView {
                id: plist
                anchors.fill: parent; anchors.margins: 1; clip: true
                model: win.progs
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                header: Rectangle {
                    width: plist.width; height: 26; color: Theme.panel
                    Text { x: 46; anchors.verticalCenter: parent.verticalCenter; text: "Program"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
                    Text { x: parent.width - 330; anchors.verticalCenter: parent.verticalCenter; text: "Állapot"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
                    Text { x: parent.width - 170; anchors.verticalCenter: parent.verticalCenter; text: "CPU"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
                    Text { x: parent.width - 95; anchors.verticalCenter: parent.verticalCenter; text: "Memória (PSS)"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 11 }
                }
                delegate: Rectangle {
                    required property var modelData
                    width: plist.width; height: 48
                    color: modelData.key === win.selKey ? Theme.selected : (pma.containsMouse ? Theme.panel : "transparent")
                    FIcon { x: 12; anchors.verticalCenter: parent.verticalCenter; size: 24
                            name: modelData.kind === "windows" ? "app-laser" : modelData.kind === "flatpak" ? "app-package" : "app-app" }
                    Column {
                        x: 46; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 46 - 340
                        Text { width: parent.width; text: modelData.name; elide: Text.ElideRight; color: Theme.text
                               font.family: Theme.font; font.pixelSize: 13; font.bold: true }
                        Text { width: parent.width; text: modelData.titles; elide: Text.ElideRight; color: Theme.dim
                               font.family: Theme.font; font.pixelSize: 11 }
                    }
                    Rectangle {
                        x: parent.width - 332; anchors.verticalCenter: parent.verticalCenter
                        width: stxt.implicitWidth + 16; height: 22; radius: 11
                        color: modelData.status === "hung" ? Theme.danger : "transparent"
                        border.color: modelData.status === "hung" ? Theme.danger : Theme.border
                        Text { id: stxt; anchors.centerIn: parent; color: modelData.status === "hung" ? "white" : Theme.dim
                               text: modelData.status === "hung" ? "Nem válaszol" : modelData.status === "ok" ? "Fut" : "Fut (nem ellenőrizhető)"
                               font.family: Theme.font; font.pixelSize: 11; font.bold: modelData.status === "hung" }
                    }
                    Text { x: parent.width - 170; anchors.verticalCenter: parent.verticalCenter; text: modelData.cpu + " %"
                           color: Theme.text; font.family: Theme.mono; font.pixelSize: 12 }
                    Text { x: parent.width - 95; anchors.verticalCenter: parent.verticalCenter; text: modelData.memText
                           color: Theme.text; font.family: Theme.mono; font.pixelSize: 12 }
                    MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true
                                onClicked: win.selKey = modelData.key
                                onDoubleClicked: { win.selKey = modelData.key; tasks.act("activate", modelData.key) } }
                }
                Text { anchors.centerIn: parent; visible: win.progs.length === 0; text: "Nincs futó program (ablak)."
                       color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }
            }
        }
        // --- folyamatok ---
        Rectangle {
            visible: win.tab === 1
            width: parent.width - 24; x: 12; height: win.height - 54 - 40 - 64
            color: Theme.base; border.color: Theme.border
            ListView {
                id: flist
                anchors.fill: parent; anchors.margins: 1; clip: true
                model: win.procs
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                header: Rectangle {
                    width: flist.width; height: 26; color: Theme.panel
                    Repeater {
                        model: [[10, "Folyamat"], [flist.width - 300, "Azonosító"], [flist.width - 200, "CPU"], [flist.width - 110, "Memória (PSS)"]]
                        Text { x: modelData[0]; anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; color: Theme.dim
                               font.family: Theme.font; font.pixelSize: 11 }
                    }
                }
                delegate: Rectangle {
                    required property var modelData
                    width: flist.width; height: 30
                    color: modelData.pid === win.selPid ? Theme.selected : (fma.containsMouse ? Theme.panel : "transparent")
                    Text { x: 10; width: parent.width - 320; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                           text: modelData.name + "   " + modelData.cmd; color: Theme.text; font.family: Theme.font; font.pixelSize: 12 }
                    Text { x: parent.width - 300; anchors.verticalCenter: parent.verticalCenter; text: modelData.pid
                           color: Theme.dim; font.family: Theme.mono; font.pixelSize: 12 }
                    Text { x: parent.width - 200; anchors.verticalCenter: parent.verticalCenter; text: modelData.cpu + " %"
                           color: Theme.text; font.family: Theme.mono; font.pixelSize: 12 }
                    Text { x: parent.width - 110; anchors.verticalCenter: parent.verticalCenter; text: modelData.memText
                           color: Theme.text; font.family: Theme.mono; font.pixelSize: 12 }
                    MouseArea { id: fma; anchors.fill: parent; hoverEnabled: true; onClicked: win.selPid = modelData.pid }
                }
            }
        }
        // --- teljesítmény (0.0.90) ---
        Item {
            visible: win.tab === 2
            width: parent.width - 24; x: 12; height: win.height - 54 - 40 - 64
            Grid {
                id: pg
                anchors.fill: parent
                columns: 3; spacing: 10
                readonly property real cw: (width - 2 * spacing) / 3
                readonly property real ch: (height - spacing) / 2
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "PROCESSZOR"; value: Math.round(win.pf.cpu || 0) + " %"
                    sub: (win.pf.cores || []).length + " szál" + (win.pf.cpuTemp ? "  ·  " + win.pf.cpuTemp + " °C" : "")
                    Graph { anchors.fill: parent; a: win.hist.cpu || [] }
                }
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "MEMÓRIA"; value: Math.round(win.pf.mem || 0) + " %"
                    sub: (win.pf.memUsed || "") + " / " + (win.pf.memTotal || "")
                         + (win.pf.swapTotal && win.pf.swapTotal !== "0 B" ? "  ·  csere: " + win.pf.swapUsed : "")
                    Graph { anchors.fill: parent; a: win.hist.mem || []; b: win.hist.swap || []; ca: "#a78bfa"; cb: Theme.warn }
                }
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "HŐMÉRSÉKLET"
                    value: win.pf.cpuTemp ? win.pf.cpuTemp + " °C" : "—"
                    sub: "processzor" + (win.pf.gpuTemp ? "  ·  grafika: " + win.pf.gpuTemp + " °C" : "")
                    Graph { anchors.fill: parent; a: win.hist.cpuTemp || []; b: win.hist.gpuTemp || []; ca: Theme.warn; cb: Theme.ok }
                }
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "LEMEZ"; value: win.rate((win.pf.diskRead || 0) + (win.pf.diskWrite || 0))
                    sub: "olvasás " + win.rate(win.pf.diskRead || 0) + "  ·  írás " + win.rate(win.pf.diskWrite || 0)
                    Graph { anchors.fill: parent; maxv: 0; a: win.hist.diskRead || []; b: win.hist.diskWrite || []; ca: "#38bdf8"; cb: "#f472b6" }
                }
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "HÁLÓZAT"; value: win.rate((win.pf.netRx || 0) + (win.pf.netTx || 0))
                    sub: "le " + win.rate(win.pf.netRx || 0) + "  ·  fel " + win.rate(win.pf.netTx || 0)
                    Graph { anchors.fill: parent; maxv: 0; a: win.hist.netRx || []; b: win.hist.netTx || []; ca: "#34d399"; cb: "#fbbf24" }
                }
                PerfCard {
                    width: pg.cw; height: pg.ch; title: "PROCESSZORSZÁLAK"; value: ""
                    sub: "a pillanatnyi terhelés szálanként"
                    Row {
                        anchors.fill: parent; spacing: 4
                        Repeater {
                            model: win.pf.cores || []
                            Rectangle {
                                width: Math.max(6, (parent.width - 4 * ((win.pf.cores || []).length - 1)) / Math.max(1, (win.pf.cores || []).length))
                                height: parent.height; radius: 3; color: Qt.rgba(1, 1, 1, 0.06)
                                Rectangle { anchors.bottom: parent.bottom; width: parent.width; radius: 3
                                            height: parent.height * Math.min(100, modelData) / 100
                                            color: modelData > 90 ? Theme.danger : (modelData > 70 ? Theme.warn : Theme.accent) }
                            }
                        }
                    }
                }
            }
        }
        // --- gombok ---
        Item {
            width: parent.width; height: 64
            Text { x: 14; anchors.verticalCenter: parent.verticalCenter; width: parent.width - btns.width - 40
                   text: win.msg || (tasks.busy ? "folyamatban…" : (win.tab === 0
                         ? "Bezárás: mint az ablak X gombja. Kényszerített: azonnal leállítja (a nem mentett munka elvész)."
                         : win.tab === 1 ? "Csak a saját folyamatai állíthatók le; a rendszer folyamatai nem."
                         : "Az utolsó 60 másodperc, másodpercenként mérve. A gép részletes leírása: Beállítások → Hardver."))
                   color: win.msg ? (win.msgErr ? Theme.danger : Theme.mark) : Theme.dim; wrapMode: Text.Wrap
                   font.family: Theme.font; font.pixelSize: 11 }
            Row {
                id: btns
                anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                spacing: 8
                FButton { visible: win.tab === 0; text: "Váltás"; enabled: !!win.sel
                          onClicked: tasks.act("activate", win.selKey) }
                FButton { visible: win.tab === 0; text: "Bezárás"; enabled: !!win.sel
                          onClicked: tasks.act("close", win.selKey) }
                FButton { visible: win.tab === 0; text: "Kényszerített bezárás"; danger: true; enabled: !!win.sel
                          onClicked: confirmDlg.ask("force", win.selKey, win.sel ? win.sel.name : "") }
                FButton { visible: win.tab === 1; text: "Folyamat leállítása"; danger: true; enabled: win.selPid > 0
                          onClicked: confirmDlg.ask("kill", String(win.selPid), (win.procs.find(p => p.pid === win.selPid) || {}).name || "") }
            }
        }
    }

    FDialog {
        id: confirmDlg
        property string action: ""
        property string arg: ""
        property string what: ""
        function ask(a, x, w) { action = a; arg = x; what = w; open() }
        title: action === "force" ? "Kényszerített bezárás" : "Folyamat leállítása"
        buttons: [["Mégse", ""], [action === "force" ? "Bezárás most" : "Leállítás", "danger"]]
        onButtonClicked: (i) => { close(); if (i === 1) tasks.act(action, arg) }
        Text {
            x: 20; y: 16; width: 440; wrapMode: Text.Wrap; color: Theme.text; font.family: Theme.font; font.pixelSize: 13
            text: "„" + confirmDlg.what + "” azonnal leáll" + (confirmDlg.action === "force" ? " (a program minden ablaka és folyamata)" : "") +
                  ".\nA nem mentett munka elvész."
        }
    }
}
