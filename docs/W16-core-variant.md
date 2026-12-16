# W16 — Fusion Core: kettős variáns (0.0.99)

**István (2026-12-16, 0.0.98):** a coretemp megvan (Package id 0: 53 °C), a pendrive és az SD rendben — de az
irányítópult Rendszer kártyáján a „Hőfok” kör „—”, és nincs Akku-kör (a gépben akku van, 96 %).

## Ok
A C++ fusiond (0.0.94 óta az alap) a `Properties.GetAll` és a `PropertiesChanged` a{sv}-jébe az értéket még egyszer
`QDBusVariant`-ba tette: a dróton `v` a `v`-ben (`gdbus`: `'HasBattery': <<true>>`). A Python-ügyfelek (Gio, PyQt6)
ezt csendben kibontották, ezért a tesztek és a Shell Wi-Fi / eszköz része működött; a **Fusion.Core QML-modul**
(`fusioncore.cpp`, `plain()`) viszont csak egy szintet bont → `Power.hasBattery` = false, `Hardware.cpuTemp` = 0 →
az irányítópult „nincs akku” ágon a Hőfok-kört rajzolta, „—” értékkel. A Python-fusiond (0.0.93-ban az alap) helyes volt.

## Javítás
`desktop/core/cpp/fusiond.cpp`: a GetAll és a PropertiesChanged az értéket magát teszi az a{sv}-be (a QtDBus maga
csomagolja variánsba); a `Get` válasza marad `QDBusVariant` (ott ez az egyetlen szint).

## Ellenőrzés
- A kép QML-moduljával (chroot-build) és hamis akkuval (96 %, „Not charging”) + coretemp-pel a `CoreBridge.qml`
  Loaderben: előtte `hasBattery false, cpu 0`, utána `hasBattery true, cpu 53`.
- `tests/fusion-core-devices-test.py`: új ellenőrzés — a Power / Devices / Hardware `GetAll` egyszeres variáns
  (10/10; a régi binárissal piros). Storage 7/7, Network 7/7, szerződés 17/17. A Shell eszköz-ága (PyQt6) rendben.
- `fusion core selftest`: a QML-próba a C++-változattal fut (ha van), és a `Power.state`-et is kéri — a régi
  binárissal `qml=hiba:nincs-adat`, az újjal `ok`.

## Nem ellenőrzött
A ZBookon: az irányítópult Akku-köre (96 %), a „Fusion Core” sor (processzor 53 °C), töltő ki / be.
