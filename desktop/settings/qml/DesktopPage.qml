// Asztal: megjelenés (kiemelőszín, lekerekítés, kompozitor — 0.0.87; háttérkép, elmosás — 0.0.88), irányítópult,
// háttérszín, billentyűk
import QtQuick
import QtQuick.Controls
import FusionUI

SettingsPage {
    id: p
    title: "Asztal"
    property string bg: settings.background()
    property var st: settings.styleState()
    property string msg: ""
    function setStyle(k, v) { p.msg = settings.setStyle(k, v); p.st = settings.styleState() }
    Section {
        title: "MEGJELENÉS"
        Item {
            width: parent.width; height: wpFlow.implicitHeight + 40
            Text { x: 14; y: 10; text: "Háttérkép"; color: Theme.text; font.family: Theme.font; font.pixelSize: 13 }
            Flow {
                id: wpFlow
                x: 14; y: 34; width: parent.width - 28; spacing: 10
                Repeater {
                    model: p.st.wallpapers
                    Column {
                        spacing: 4
                        Rectangle {
                            width: 128; height: 72; radius: Theme.radius + 2; clip: true
                            color: p.bg
                            border.color: p.st.wallpaper === modelData.id ? Theme.accent : Theme.border
                            border.width: p.st.wallpaper === modelData.id ? 3 : 1
                            Image { anchors.fill: parent; anchors.margins: parent.border.width; source: modelData.file
                                    visible: modelData.file !== ""; fillMode: Image.PreserveAspectCrop
                                    sourceSize.width: 256; asynchronous: true }
                            MouseArea { anchors.fill: parent; onClicked: p.setStyle("wallpaper", modelData.id) }
                        }
                        Text { width: 128; horizontalAlignment: Text.AlignHCenter; text: modelData.name
                               color: p.st.wallpaper === modelData.id ? Theme.text : Theme.dim
                               font.family: Theme.font; font.pixelSize: 11 }
                    }
                }
            }
        }
        InfoRow {
            label: "Kiemelőszín"; value: ""
            Row {
                spacing: 6; anchors.verticalCenter: parent.verticalCenter
                Repeater {
                    model: p.st.accents
                    Rectangle {
                        width: 26; height: 26; radius: 13; color: modelData.color
                        border.color: p.st.accent === modelData.color ? Theme.text : "transparent"; border.width: 2
                        MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; onClicked: p.setStyle("accent", modelData.color) }
                        ToolTipLite { text: modelData.name; show: am.containsMouse }
                    }
                }
            }
        }
        InfoRow {
            label: "Sarkok"; value: "Az ablakok, gombok és mezők lekerekítése"
            Repeater {
                model: p.st.cornerList
                FButton { text: modelData.name; checked: p.st.corners === modelData.id; onClicked: p.setStyle("corners", modelData.id) }
            }
        }
        InfoRow {
            label: "Dokk"
            value: p.st.dock === "auto" ? "Nem foglal helyet: elbújik, ha egy ablak rálóg; az egeret a képernyő aljára húzva előjön."
                                        : "Mindig látszik; a teljes méretre nagyított ablakok fölötte érnek véget."
            Repeater {
                model: p.st.dockModes
                FButton { text: modelData.name; checked: p.st.dock === modelData.id; onClicked: p.setStyle("dock", modelData.id) }
            }
        }
        InfoRow {
            label: "Kompozitor"
            value: p.st.backend === "off" ? "Ezen a grafikus hardveren nem érhető el (firmware framebuffer)"
                   : "Lekerekített ablaksarkok, árnyék, finom áttűnés (picom, " + (p.st.backend === "glx" ? "OpenGL" : "XRender") + ")."
                     + " Lassú gépen vagy rajzolási hibánál kapcsold ki."
            FCheck { text: "bekapcsolva"; enabled: p.st.backend !== "off"; checked: p.st.compositor; onToggled: p.setStyle("compositor", checked) }
        }
        InfoRow {
            label: "Elmosás"
            value: p.st.backend === "glx" ? "Áttetsző felső sáv, dokk és felugrók; mögöttük elmosva látszik a háttér."
                   : "Csak OpenGL-es kompozitorral (grafikus kártya); XRendernél a panelek áttetszők, de nincs elmosás."
            FCheck { text: "bekapcsolva"; enabled: p.st.compositor && p.st.backend === "glx"; checked: p.st.blur
                     onToggled: p.setStyle("blur", checked) }
        }
        Text { width: parent.width; padding: 14; wrapMode: Text.Wrap; font.family: Theme.font; font.pixelSize: 12
               color: p.msg ? Theme.warn : Theme.dim
               text: p.msg ? p.msg : "A változás azonnal érvényes a felső sávon, a dokkon és az ablakkereteken; a már nyitott programok a következő indításukkor veszik át." }
    }
    Section {
        title: "IRÁNYÍTÓPULT"
        Item { width: parent.width; height: 48
            FCheck { x: 14; anchors.verticalCenter: parent.verticalCenter; checked: settings.dashboard()
                     text: "Irányítópult az asztalon (lézer, nyomtató, hálózat, rendszer, meghajtók, programok)"
                     onToggled: settings.setDashboard(checked) } }
    }
    Section {
        title: "HÁTTÉRSZÍN (az „Egyszínű” háttérképnél, és amíg a kép betölt)"
        Flow {
            width: parent.width; padding: 14; spacing: 10
            Repeater {
                model: ["#16202b", "#0d1117", "#1b2a1f", "#2a1f2d", "#1f2a36", "#2b2b2b", "#10263a", "#303846"]
                Rectangle {
                    width: 72; height: 48; radius: Theme.radius; color: modelData
                    border.color: p.bg.toLowerCase() === modelData ? Theme.accent : Theme.border; border.width: p.bg.toLowerCase() === modelData ? 2 : 1
                    MouseArea { anchors.fill: parent; onClicked: { settings.setBackground(modelData); p.bg = modelData } }
                }
            }
        }
    }
    Section {
        title: "BILLENTYŰK"
        InfoRow { label: "Indító (kereső)"; value: "Super (Windows-gomb), Alt+F1" }
        InfoRow { label: "Programtár"; value: "Super+A, vagy a dokk bal szélén a rács-gomb" }
        InfoRow { label: "Asztalok áttekintése"; value: "Super+W, vagy a felső sáv bal szélén a pöttyök" }
        InfoRow { label: "Asztalváltás"; value: "Ctrl+Alt+← / → / ↑ / ↓, Ctrl+Alt+1 … 4; ablak át a szomszéd asztalra: Ctrl+Alt+Shift+nyíl" }
        InfoRow { label: "Ablakváltás"; value: "Alt+Tab" }
        InfoRow { label: "Ablak bezárása"; value: "Alt+F4" }
        InfoRow { label: "Teljes méret"; value: "Alt+F10" }
        InfoRow { label: "Fájlkezelő"; value: "Ctrl+Alt+E" }
        InfoRow { label: "Beállítások"; value: "Ctrl+Alt+S" }
        InfoRow { label: "Terminál"; value: "Ctrl+Alt+T" }
        InfoRow { label: "Billentyűzetkiosztás"; value: "magyar (hu)" }
    }
}
