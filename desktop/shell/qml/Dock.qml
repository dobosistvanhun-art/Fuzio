// Fúzió — Fúzió Shell: dokk (0.0.87, COSMIC-szerű) — lent középen lebegő ikonsor
// programtár gomb | rögzített kedvencek | futó programok (csoportosítva). A pöttyök a nyitott ablakokat jelzik.
// Bal gomb: indítás / előre hozás (több ablaknál sorban a következő; az egyetlen aktív ablak kis méretre kerül)
// Középső gomb: új ablak · Jobb gomb: ablakok, rögzítés, sorrend, bezárás · Görgetés: az ablakai között.
import QtQuick
import FusionUI

Rectangle {
    id: dock
    color: Theme.glassBg
    radius: Theme.glass ? 18 : Theme.radius + 6
    implicitWidth: row.width + 16
    border.color: Theme.glassBorder; border.width: 1

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 4

        // programtár
        Rectangle {
            width: 54; height: 54; radius: Theme.radius + 4
            color: shell.overlay === "library" ? Theme.selected : (lma.containsMouse ? Theme.hover : "transparent")
            Grid {
                anchors.centerIn: parent; columns: 3; spacing: 3
                Repeater { model: 9; Rectangle { width: 7; height: 7; radius: 2.5; color: Theme.text; opacity: 0.85 } }
            }
            MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true; onClicked: shell.toggleLibrary() }
            ToolTipLite { text: "Programok (Super+A)"; show: lma.containsMouse }
        }
        Rectangle { width: 1; height: 36; color: Theme.glassBorder; anchors.verticalCenter: parent.verticalCenter }

        Repeater {
            model: shell.dock
            delegate: Rectangle {
                id: cell
                width: 54; height: 54; radius: Theme.radius + 4
                color: modelData.active ? Theme.selected : (ima.containsMouse ? Theme.hover : "transparent")
                FIcon { anchors.centerIn: parent; anchors.verticalCenterOffset: -3; size: 40
                        name: modelData.iconFile ? modelData.iconFile : "app-" + modelData.icon }
                // nyitott ablakok: 1–3 pötty (az aktív a kiemelőszínnel)
                Row {
                    anchors.bottom: parent.bottom; anchors.bottomMargin: 2; anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 3
                    Repeater {
                        model: Math.min(3, modelData.windows.length)
                        Rectangle { width: modelData.active && index === 0 ? 10 : 4; height: 4; radius: 2
                                    color: modelData.active ? Theme.accent : Theme.dim }
                    }
                }
                MouseArea {
                    id: ima; anchors.fill: parent; hoverEnabled: true
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
                    onClicked: (m) => {
                        if (m.button === Qt.RightButton) shell.dockMenuOpen(modelData.key, cell.mapToGlobal(cell.width / 2, 0).x)
                        else if (m.button === Qt.MiddleButton) { if (modelData.appId) shell.launch(modelData.appId) }
                        else shell.dockClick(modelData.key)
                    }
                    onWheel: (w) => shell.dockClick(modelData.key)
                }
                ToolTipLite {
                    show: ima.containsMouse
                    text: modelData.name + (modelData.windows.length > 1 ? "  (" + modelData.windows.length + " ablak)"
                                            : modelData.windows.length === 1 && modelData.windows[0].title !== modelData.name
                                              ? "\n" + modelData.windows[0].title : "")
                          + (modelData.windows.length ? "" : (modelData.pinned ? "\n(kattintás: indítás)" : ""))
                }
            }
        }
    }
}
