# W10 — saját színes ikonkészlet, rendszerfigyelő, Hardver-oldal (0.0.90)

**István látványterve (2026-12-16) alapján, a 0.0.88-ban vállalt sorrendben:** színes, lekerekített ikonok;
rendszerfigyelő grafikonokkal; Hardver-oldal a Beállításokban. István: „mehet minden végig, csak a nagyobb munkák
után tesztelünk”.

## Mi változott

| Hol | Mi |
|---|---|
| `tools/make-icons.py`, `desktop/icons/app-*.svg` (28) | új csempe: 22×22-es, 5,5-ös sugarú lekerekített négyzet függőleges színátmenettel (programonként világos → sötét pár), halvány fényes felső rész, vékony világos szegély; a fehér rajzolat 0,68-os méretben, alatta eltolt, áttetsző fekete másolat (árnyék — a Qt SVG-megjelenítője nem ismer szűrőt). A korábban kézzel írt ikonok (FusionAI, Bluetooth, Kamera, Nyomtatók, Felhasználók, DOS, Vas & Króm) is a generátorba kerültek. Újrarajzolás: `python3 tools/make-icons.py` |
| `desktop/shell/qml/Library.qml` | a saját ikon csempe nélkül, 64 px; a külső programok (Flatpak, Windows) ikonja továbbra is színes alapon |
| `desktop/lib/fusion/hwinfo.py` (új) | `inventory()`: DMI (gép, alaplap, BIOS), UEFI/BIOS, processzor (magok, szálak, órajel, szabályozó, virtualizáció), memória (zram, csere), PCI-grafika (név a `pci.ids`-ből, ha van; meghajtó; videómemória; hőfok), kijelzőprofil, lemezek (SSD/HDD, busz), hálózat (Wi-Fi/Ethernet, meghajtó, állapot), hangkártyák és HDA-kodekek, USB-eszközök, akku (kapacitás a gyárihoz képest, ciklus), hőmérők (hwmon). `Monitor().sample()`: processzor összesen és szálanként (`/proc/stat`), memória, csere, lemez (csak teljes lemezek), hálózat (`lo` nélkül), processzor- és GPU-hőfok. Minden root nélkül, csak olvas |
| `desktop/lib/fusion/cli.py` | `fusion hwinfo [--json]`, `fusion hwinfo monitor [--json]` |
| `desktop/tasks/` | Feladatkezelő → **Teljesítmény** fül: 6 kártya (processzor, memória + csere, hőmérséklet, lemez olvasás / írás, hálózat le / fel, szálankénti oszlopok), másodpercenként, 60 mp-es előzmény; `fusion-tasks --teljesitmeny` (ha már fut: előre jön ezen a fülön); Ctrl+Tab a három fül között; önteszt: `FUSION-TASKS: PERF` |
| `desktop/settings/` | új oldal: **Hardver** (`HardwarePage.qml`, `hardwareRefresh` slot a `system` részben; `fusion-settings hardware`); a Rendszer oldal ikonja „info” |
| `desktop/apps.json` | keresőbejegyzés: Hardver, Teljesítmény |
| `docs/api/cli.md`, `docs/api/python.md` | a `fusion hwinfo` és a `fusion.hwinfo` leírása |
| `tests/fusion-api-test.py` | hamis sysfs / procfs (ZBook-szerű gép): leltár és két mérés — 88/88 |

## Kipróbálva (a felhőben)
- Ikon-mintalap a Qt saját SVG-megjelenítőjével (80 és 40 px): mind a 28 ikon helyesen rajzolódik (színátmenet,
  szegély, árnyék); a programtár képernyőképe az új ikonokkal.
- Feladatkezelő → Teljesítmény Xvfb-ben, terhelés alatt (a grafikonok mozognak, a szálankénti oszlopok jelzik a
  100 %-ot); `fusion_tasks_app.py --selftest`: RESULT ok, PERF ok.
- Beállítások → Hardver Xvfb-ben (a felhőgépen: virtuális lemezek, nincs GPU / hőmérő); Beállítások önteszt: QML ok,
  SLOTS used=122 ok.
- `fusion hwinfo`, `fusion hwinfo monitor`, `--json`.

## Nem ellenőrzött (a ZBookon kell)
- A valódi hardver adatai: a Quadro neve (a `pci.ids`-ből — a képben a `pciutils` hozza), a Nouveau
  hőfoka, a coretemp, az akku kapacitása, a HDA-kodek neve, a Wi-Fi.
- Az ikonok élessége a ZBook 1920×1080-as kijelzőjén, a dokkban (40 px) és a felső sávban.

## Visszavonás
- Ikonok: `git checkout 5f91a50 -- tools/make-icons.py desktop/icons` (a 0.0.89-es állapot).
- A Hardver-oldal és a Teljesítmény fül önálló: a `Settings.qml` lapbejegyzése és a `Tasks.qml` harmadik füle törölhető.
