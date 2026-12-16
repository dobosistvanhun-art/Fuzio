// Fusion Core híd (0.0.93): a Fusion.Core QML-modul (C++, a képben) adatai az irányítópultnak. Külön fájl, mert az
// `import Fusion.Core` hibája (pl. a forrásfából futtatva nincs lefordított modul) csak ezt a Loadert érinti — az
// irányítópult ilyenkor a saját (Python) adataiból rajzol.
import QtQuick
import Fusion.Core

Item {
    readonly property bool ok: Power.available
    readonly property bool hasBattery: Power.hasBattery
    readonly property int percent: Power.percent
    readonly property string state: Power.state
    readonly property bool onAc: Power.onAc
    readonly property string summary: Power.summary
    readonly property int cpuTemp: Hardware.cpuTemp
    readonly property int gpuTemp: Hardware.gpuTemp
    readonly property string implementation: Hardware.implementation
}
