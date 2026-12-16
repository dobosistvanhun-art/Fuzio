# W11 — Fusion Core: szerződés, két megvalósítás, mérés (0.0.93)

**István (2026-12-16):** „4. és 3. pont mehet” — (4) az architekturális audit első Core-lépése (Hardware + Power
prototípus, mérés a ZBookon), (3) magyar billentyűzet a mentőhéjban. „Folytathatod, a végén mehet a mainre.”

Az audit (0.0.87, Claude Doc „Fúzió architekturális audit”) sorrendje: **(1) a szerződés** (D-Bus-felületek) →
**(2) egy modul kétféleképpen** (Python és minimális C++ a `Fusion.Core` QML-modullal; az irányítópult akku- és
hőfok-kártyája erre áll át) → **kapu: ZBookos mérés** → nyelvi döntés → (3) a Shell lekérdezései eseményekre …
A 0.0.93 az (1)–(2) lépés; a kapu (mérés, döntés) István gépén jön.

## Mi készült

| Hol | Mi |
|---|---|
| `docs/api/core.md`, `desktop/core/dbus/org.fusionos.Core.xml` | a szerződés: busz, név, utak, szabályok (változás = `PropertiesChanged`, csak a változottak; hiányzó adat = `-1` / `""` / `none`; hibanevek; változatkezelés), a három felület, a tervezett modulok listája (**István jóváhagyására vár**) |
| `desktop/core/fusiond.py` | **A — Python**: Gio / GLib (Qt nélkül, hogy kicsi maradjon), netlink uevent (power_supply) + 60 mp-es újraolvasás, hőmérők 5 mp-enként (jelzés ≥ 1 °C-nál); a `fusion.power` és a `fusion.hwinfo` logikáját használja |
| `desktop/core/cpp/fusiond.cpp` | **B — C++**: Qt Core + D-Bus, `QDBusVirtualObject` (Introspect a szerződés XML-jéből), `QSocketNotifier` a netlinkre; ugyanaz a logika (az összegző sor betűre ugyanaz); `Inventory` → `fusion hwinfo --json` |
| `desktop/core/cpp/fusioncore.*` | **Fusion.Core QML-modul** (egyetlen `.so`): `Power`, `Hardware` singletonok, aszinkron `GetAll`, frissítés a jelzésekre, újraolvasás a szolgáltatás újraindulásakor |
| `desktop/core/fusiond` | indító: `~/.config/fusion/core-impl` (`python` alap / `cpp`) |
| `rootfs/overlay/usr/share/dbus-1/services/org.fusionos.Core.service`, `…/systemd/user/fusion-core.service` | D-Bus-aktiválás (az első kérés indítja) a systemd felhasználói egységén át (`Restart=on-failure`) |
| `desktop/shell/qml/CoreBridge.qml`, `Desktop.qml` | az irányítópult Rendszer kártyája: az akku (mérő + összegző sor) és a hőfok a Core-ból, és egy „Fusion Core” sor (melyik megvalósítás, processzor- / grafikahőfok); ha a modul nem tölthető be (pl. a forrásfából futtatva), a régi adatokból |
| `desktop/lib/fusion/core.py`, `fusion core …` | állapot, `use python|cpp`, `selftest`, `bench` |
| `desktop/core/fusion-core-bench` | a mérés (lásd lent) |
| `build/steps/core.sh`, `build/fusion-build core` | a C++-rész fordítása build-chrootban (noble, Qt 6.4 — a kép Qt-ja; ~2 perc), gyorsítótárazva; a `rootfs` lépés magától futtatja, ha kell |
| `rootfs/customize.sh`, `rootfs/packages.list` | a `core` mappa a képbe (a C++-forrás nélkül), a `fusiond-cpp` és a QML-modul; `ldd`-ellenőrzés; csomagok: `libqt6dbus6t64`, `libqt6qml6`, `dbus-user-session` |
| `tests/fusion-core-test.py` | szerződés-teszt hamis /sys-szel, saját buszon: mindkét megvalósítás (indulás, Ping, Power, Hardware, Introspect, hibanév, `PropertiesChanged` csak a változottakkal), és hogy a kettő ugyanazt adja; a build `test` lépése is futtatja |
| `fusion-selftest`, `build/steps/test.sh` | `FUSION-CORE: python=ok:python cpp=ok:cpp qml=ok session=ok:python` |
| `tools/make-console-keymap.py`, `initramfs/fusion/hu.bmap`, `init`, `build.sh` | (3) magyar billentyűzet a mentőhéjban (`loadkmap`) |

## Kipróbálva (a felhőben)
- Szerződés-teszt: **17/17** (Python és a build-chrootban fordított C++).
- `fusion core selftest`: python ok, cpp ok, qml ok (a chrootban fordított bővítmény a PyQt6 QML-motorjában); a
  D-Bus-aktiválás külön buszon mindkét megvalósítással (`fusion core` → „fut (python)” / „fut (cpp)”).
- Az irányítópult Xvfb-ben, hamis akkuval: 81 % → (a fájl átírása, `Refresh`) → 35 % a jelzésre, lekérdezés nélkül;
  a „Fusion Core: python · processzor 47 °C” sor.
- `build/fusion-build core` (mmdebstrap, noble): ~100 mp, a kimenet függősége csak a Qt 6 (`ldd`).
- A mérés a felhőgépen (nem a ZBook! csak a módszer próbája): indulás python ~60–85 ms / cpp ~13–21 ms,
  RSS 19,7 / 11,8 MB, PSS 13,6 / 9,1 MB, Ping 0,46 / 0,28 ms.
- Mentőhéj-billentyűzet: QEMU-ban gépelve (| \ [ @ { ő á é ű, y/z csere, Shift+AltGr: Ä Í ~).
- `tests/fusion-api-test.py` 88/88, `tests/hwprobe-test.sh` 44/44, Beállítások önteszt (QML, SLOTS).

## Nem ellenőrzött (a ZBookon kell)
- **A mérés a ZBookon** (ez a kapu): `fusion core bench` (alap: 60 mp üresjárat megvalósításonként).
- A valódi akku uevent-jelzései (a töltő be- / kihúzása azonnal látszik-e az irányítópulton), a coretemp és a Nouveau
  hőmérője.
- A D-Bus-aktiválás a valódi munkamenetben (systemd felhasználói egység), a QEMU-s build-teszt.

## A következő lépés (a kapu)
1. István a ZBookon: `fusion core bench`, és elküldi a `~/fusion-core-meres.txt`-t (vagy a képernyő fotóját).
2. Döntés a Core nyelvéről a mérés alapján (memória, ébresztések, indulás, késés) — és a modullista jóváhagyása
   (`docs/api/core.md`, „A tervezett modulok”).
3. Utána: a Shell lekérdezései eseményekre (Network → Devices → Storage …), modulonként egy változatban.

## Visszavonás
- Futó gépen: `fusion core use python` (ha a C++-változattal gond van); az irányítópult a Core nélkül is működik
  (a `CoreBridge.qml` betöltési hibájakor a régi adatokból).
- A forrásban: a 0.0.92 (`73df3df`) állapota; a `core` build-lépés önálló.

## 0.0.94 — a ZBook-mérés és ami belőle következett
- István mérése (`~/fusion-core-meres.txt`, 60 mp üresjárat): indulás python 244 / cpp 35 ms, PSS 14,7 / 4,5 MB,
  processzoridő 50 / 30 ms/perc, Ping 0,39 / 0,31 ms, Refresh 2,0 / 0,8 ms, **ébresztés 240 / 299 /perc**.
  Az akku ki-be teszt: az irányítópult azonnal váltott (uevent → jelzés → QML).
- Az ébresztés oka: **nem** a kernel eszközjelzései (István: 0 uevent 30 mp alatt, közvetlen netlink-figyeléssel), a
  felhőben (nincs hőmérő, nincs akku) 12/perc — vagyis a sysfs-olvasások: a hőmérők 5 mp-enkénti teljes körbeolvasása
  (névvel, címkével; a coretemp minden magja külön olvasás, a processzort is felébreszti).
- Javítás mindkét megvalósításban: a hőmérők listája (chip, címke, út) egyszer; 5 mp-enként csak a fő hőmérők
  (processzor-csomag, GPU), 30 mp-enként mind. A szerződés-teszt 17/17. **A ZBookon újramérendő.**
- `fusion core selftest` „qml” sora: a teszt `import QtQml`-t használt, amihez a képből hiányzik a QtQml.Models — a
  modul maga működött (az irányítópult frissült); most `import QtQuick` (a felhőben QtQml.Models nélkül próbálva: ok).
- **István döntése (2026-12-16 15:03): a Core nyelve C++; a modulok sorrendje jóváhagyva** (Network → Devices →
  Storage → Graphics → Process). A 0.0.94-ben a C++-változat lett az alap (`fusiond` indító, `fusion.core.selected()`);
  a build-teszt elvárása: `session=ok:cpp`.
