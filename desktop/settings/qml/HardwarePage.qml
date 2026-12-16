// Hardver (0.0.90): a gép részletes leírása — gép, processzor, memória, grafika, lemezek, hálózat, hang, USB, akku,
// hőmérők. Csak olvas (fusion.hwinfo); a terhelés grafikonjai: Feladatkezelő → Teljesítmény.
import QtQuick
import QtQuick.Controls
import FusionUI

SettingsPage {
    id: p
    title: "Hardver"
    property var h: ({ machine: {}, cpu: {}, memory: {}, gpus: [], disks: [], network: [], sound: [], codecs: [], usb: [],
                       sensors: [], display: {} })
    onRefresh: settings.hardwareRefresh()
    Component.onCompleted: settings.hardwareRefresh()
    Timer { interval: 5000; running: true; repeat: true; onTriggered: settings.hardwareRefresh() }
    Connections { target: settings; function onResult(tag, r) { if (tag === "hardware" && r.cpu) p.h = r } }
    function join(a) { return a.filter(x => x).join("  ·  ") }

    Section {
        title: "GÉP"
        InfoRow { icon: "desktop"; label: "Típus"; value: p.join([p.h.machine.vendor, p.h.machine.product, p.h.machine.version]) || "—" }
        InfoRow { label: "Alaplap"; value: p.h.machine.board || "—" }
        InfoRow { label: "Firmware"; value: p.join([p.h.machine.firmware, p.h.machine.bios]) }
        InfoRow { label: "Kernel (driveralap)"; value: p.h.kernel || ""; mono: true }
        Row {
            x: 14; height: 44; spacing: 8
            FButton { text: "Teljesítmény (Feladatkezelő)"; icon: "tasks"; anchors.verticalCenter: parent.verticalCenter
                      onClicked: settings.spawn("fusion-tasks --teljesitmeny") }
        }
    }
    Section {
        title: "PROCESSZOR ÉS MEMÓRIA"
        InfoRow { icon: "chip"; label: "Processzor"; value: p.h.cpu.model || "" }
        InfoRow { label: "Magok / szálak"; value: (p.h.cpu.cores || 0) + " mag, " + (p.h.cpu.threads || 0) + " szál"
                  + (p.h.cpu.virtualization ? "  ·  virtualizáció: " + p.h.cpu.virtualization : "") }
        InfoRow { visible: !!p.h.cpu.maxMHz; label: "Órajel"; value: (p.h.cpu.minMHz || 0) + "–" + (p.h.cpu.maxMHz || 0) + " MHz"
                  + (p.h.cpu.governor ? "  ·  szabályozó: " + p.h.cpu.governor : "") }
        InfoRow { label: "Memória"; value: (p.h.memory.total || "") + (p.h.memory.zram ? "  ·  zram (tömörített csere): " + p.h.memory.zram : "")
                  + (p.h.memory.swap && p.h.memory.swap !== "0 B" ? "  ·  csere: " + p.h.memory.swap : "") }
    }
    Section {
        title: "GRAFIKA"
        Repeater {
            model: p.h.gpus
            InfoRow {
                icon: index === 0 ? "display" : ""
                label: modelData.bootVga ? "Kártya (aktív)" : "Kártya"
                value: p.join([modelData.vendor, modelData.name]) + "\n" + p.join(["meghajtó: " + (modelData.driver || "nincs"),
                       modelData.id, modelData.vram, modelData.tempC ? modelData.tempC + " °C" : ""])
            }
        }
        InfoRow { label: "Kijelzőprofil"; value: (p.h.display.profileName || p.h.display.profile || "—")
                  + (p.h.display.status ? "  (" + p.h.display.status + ")" : "") }
    }
    Section {
        title: "LEMEZEK"
        Repeater {
            model: p.h.disks
            InfoRow { icon: modelData.removable ? "drive-usb" : "drive"; label: modelData.name
                      value: p.join([modelData.model, modelData.size, modelData.kind, modelData.bus]) }
        }
    }
    Section {
        title: "HÁLÓZAT, HANG"
        Repeater {
            model: p.h.network
            InfoRow { icon: modelData.type === "Wi-Fi" ? "wifi" : "web"; label: modelData.type + " (" + modelData.name + ")"
                      value: p.join(["meghajtó: " + modelData.driver, modelData.state === "up" ? "kapcsolódva" : "nincs kapcsolat", modelData.speed]) }
        }
        Repeater {
            model: p.h.sound
            InfoRow { icon: index === 0 ? "speaker" : ""; label: "Hangkártya"; value: modelData.name }
        }
        InfoRow { visible: (p.h.codecs || []).length > 0; label: "Hangkodek"; value: (p.h.codecs || []).join("\n") }
    }
    Section {
        title: "AKKUMULÁTOR"
        visible: !!p.h.battery
        InfoRow { icon: "power"; label: "Akku"; value: p.h.battery ? p.join([p.h.battery.vendor, p.h.battery.model, p.h.battery.tech]) : "" }
        InfoRow { label: "Állapot"; value: p.h.battery ? p.join([(p.h.battery.percent !== null ? p.h.battery.percent + " %" : ""),
                  p.h.battery.status, p.h.battery.health !== null ? "kapacitás a gyárihoz képest: " + p.h.battery.health + " %" : "",
                  p.h.battery.cycles ? p.h.battery.cycles + " ciklus" : ""]) : ""
                  valueColor: p.h.battery && p.h.battery.health !== null && p.h.battery.health < 60 ? Theme.warn : Theme.text }
    }
    Section {
        title: "HŐMÉRSÉKLET"
        Text { visible: (p.h.sensors || []).length === 0; x: 14; height: 40; verticalAlignment: Text.AlignVCenter
               text: "Nincs hőmérő (virtuális gép?)"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }
        Repeater {
            model: p.h.sensors
            InfoRow { label: modelData.chip; value: modelData.label + ":  " + modelData.c + " °C"
                      valueColor: modelData.c >= 90 ? Theme.danger : (modelData.c >= 75 ? Theme.warn : Theme.text) }
        }
    }
    Section {
        title: "USB-ESZKÖZÖK"
        Text { visible: (p.h.usb || []).length === 0; x: 14; height: 40; verticalAlignment: Text.AlignVCenter
               text: "Nincs USB-eszköz"; color: Theme.dim; font.family: Theme.font; font.pixelSize: 13 }
        Repeater {
            model: p.h.usb
            InfoRow { icon: index === 0 ? "usb" : ""; label: modelData.id; mono: false
                      value: p.join([modelData.vendor, modelData.name, modelData.speed ? modelData.speed + " Mbit/s" : ""]) }
        }
    }
}
