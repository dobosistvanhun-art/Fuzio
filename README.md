# Fúzió

*(Korábbi neve: FusionOS — a 0.0.52-től Fúzió, mert a FusionOS nevet más cégek már használják.
A belső parancsok, a `fusion-…` nevek és a fusion felhasználó változatlanok.)*

Saját felhasználói és rendszerabsztrakcióval rendelkező operációs rendszer.
A Linux kernel itt infrastruktúra és driver-alap, nem a Fúzió identitása.
Célgép: HP ZBook 15 G2 (Quadro K1100M, diszkrét mód).

**Állapot: M6 — Fúzió Desktop** (folyamatban).
Lezárva: M4 (LightBurn 2.1 + COM3 + GRBL), M5 (Klipper), M0 (build-környezet, EFI-boot), M1 (alaprendszer), M2 (grafika, NVIDIA 470 — ZBook:
OpenGL 4.6, Vulkan 1.2.175), M3 (USB/hardverréteg — ZBook: `/dev/fusion/laser` → `Grbl 1.1h`).

## M6 — Fúzió Desktop

A felületi technika a ZBookon mért adatok alapján: **Qt 6 / Qt Quick (QML)**, Python háttérrésszel
(a mérés és a döntés: `docs/M6-meres.md`). Az ablakokat a JWM kezeli (FusionDark, saját tálca nélkül).
Ellenőrzés a ZBookon: `docs/M6-ellenorzes.md`.

- **Fúzió Shell** (`fusion-shell`; 0.0.87 óta COSMIC-szerű): felső sáv (asztalok, Programok, óra + naptár középen,
  lézer/nyomtató/meghajtó jelzés, Wi-Fi, hang, értesítések, kikapcsolás), lent lebegő dokk (rögzített kedvencek és futó
  programok), indító (Super: keresés programokra, beállításokra, fájlokra), programtár (Super+A), asztalok áttekintése
  (Super+W, négy asztal), kompozitor (picom: lekerekített sarkok, árnyék, 0.0.88 óta áttetsző panelek elmosással és
  háttérkép; kiemelőszín választható), értesítések a szabványos
  `org.freedesktop.Notifications` szolgáltatással (`fusion-notify`, `notify-send`), értesítésközpont
- **Fájlkezelő** (`fusion-files`): kétpaneles; F3–F8, Tab, jelölés, vágólap, húzás, keresés (Alt+F7),
  könyvtár-összehasonlítás, rejtett fájlok, ZIP/TAR, nézőke és szerkesztő, meghajtók (csatolás, kiadás)
- **Beállítások** (`fusion-settings [oldal]`): Wi-Fi, Kijelző, Eszközök, Nyomtató, Hang, Programkezelő, Programbolt, Asztal, Rendszerfrissítés, Hibajelentés, Rendszer
- **Programbolt** (Start → Programbolt): a Flathub katalógusa (népszerű, kategóriák, keresés, részletek,
  képernyőképek) — a telepítést a Programkezelő végzi. Ellenőrzés: `docs/M6h-programbolt-hang.md`
- **Start menü csoportokkal** (Műhely, Grafika, Iroda, Internet, … Rendszer; Gyakran használt; jobb gomb: áthelyezés)
- **Fejlesztői eszközök** (Programkezelő; `fusion-dev`): Node.js LTS a DATA-n, Wrangler, git. Ellenőrzés: `docs/M6j-startmenu-fejlesztes.md`
- **Lomtár** (Fájlkezelő): a törlés a szabványos lomtárba tesz (Ctrl+Z visszavonás, visszaállítás az eredeti helyre, Shift+Del végleges törlés); Drive-panel mellett sem lassú. Ellenőrzés: `docs/M6j-startmenu-fejlesztes.md`
- **Letöltések** mappa (XDG — a Flatpak-programok, pl. a Firefox ide mentenek) és **Megnyitás ezzel…** (Shift+Enter, „mindig ezzel”) a Fájlkezelőben. Ellenőrzés: `docs/M6k-letoltes-tarsitas.md`
- **A/B frissítés** (M7): az új rendszer a nem aktív slotba kerül és próbaként indul (systemd-boot boot-számlálás, 3 lehetőség); sikeres indulás után véglegesül, különben magától a korábbi indul. `fusion-update`, Minten `fusion-build update` (A/B) és `--hibas-proba`. Ellenőrzés: `docs/M7a-ab-frissites.md`
- **Rendszerfrissítés fájlból** (Beállítások → Rendszerfrissítés): `.fupd` a Letöltésekből / pendrive-ról, újraindítás a Fúzióba, értesítés véglegesítéskor / visszaálláskor. **Feladatkezelő** (Ctrl+Alt+Del): „nem válaszol” felismerés, bezárás, kényszerített bezárás. Ellenőrzés: `docs/M7b-frissites-feladatkezelo.md`, lezárás: `docs/M7c-lezaras.md`
- **Lemezkezelő** (Start → Lemezkezelő; `fusion-disks`): lemezek és partíciók, állapot (SMART), formázás (FAT32, exFAT, NTFS, ext4), címke, partíció létrehozása / törlése — gépelt megerősítéssel; a Fúzió saját lemeze csak megtekinthető. **Hibajelentés** (Beállítások → Hibajelentés; `fusion-report`): a rendszer állapota egy maszkolt szövegfájlban, nem küld adatot sehova. Ellenőrzés: `docs/T1-lemezkezelo-hibajelentes.md`
- **Telepítő pendrive** (T2; Minten: `sudo build/fusion-build installer /dev/sdX`): a **Fúzió Telepítő** — új telepítés egy lemezre, vagy egy meglévő Fúzió újratelepítése a DATA (programok, Wi-Fi, beállítások) megőrzésével; Mint nélkül, bármelyik gépen. Ellenőrzés: `docs/T2-telepito.md`. **T3:** telepítő pendrive a Fúzióból is (Rendszerfrissítés → „Telepítő pendrive készítése…”), **Mentés** (Beállítások → Mentés: a DATA egy külső lemezre), visszaállítás a telepítőben, Wi-Fi átvétele — `docs/T3-mentes-telepito.md`
- **0.0.30 (j1) javító kör**: gyors Programkezelő-lista, nagyobb / csoportosított / görgethető Programok az asztalon, PSS-memória a Feladatkezelőben, `build/fusion-build cache-export` (a rögzített csomagok mentése), mérési boot-bejegyzések (Intel grafika, Nouveau, szoftveres felület) — `docs/J1-javitasok.md`
- **0.0.31 (j2)**: a mérési boot-bejegyzéseket a rendszer maga pótolja, és UEFI-bejegyzésként (F9: „Fusion meres - …”) is felveszi; az asztali Programok a tálca felett ér véget — `docs/J2-boot-bejegyzesek.md`
- **0.0.32 (j3)**: Beállítások → Kijelző → Felület rajzolása (grafikus kártya / szoftveres); az Xorg csak a kiválasztott adaptert használja; pam_lastlog-hiba javítva — `docs/J3-felulet-rajzolas.md`
- **0.0.33 (j4)**: rendszerkép-írás 32 MiB-os adagokban, kiesett pendrive = azonnali, érthető hiba; a Rendszerfrissítés oldal nem vár a pendrive-ra; tisztább naplók — `docs/J4-pendrive-iras.md`
- **0.0.34 (m8a)**: Fúzió API 1. lépés — a `fusion` Python-csomag (kv, hardware, devices, notify, x11, permissions), a kettőzések megszüntetése, látható változás nélkül — `docs/M8a-rendrakas.md`
- **0.0.35 (m8a1)**: a pendrive-ok helye `/run/media/fusion/<címke>` — így a Flatpak-programok (PrusaSlicer …) fájlválasztójában is eszközként látszanak — `docs/M8a1-pendrive-flatpak.md`
- **0.0.36 (m8b)**: Windows-programok (LightBurn) fájlválasztója: Adatok (D:, a DATA felhasználói mappái), pendrive (E:), Asztal-hivatkozások, Dokumentumok → Projektek, a „/” elrejtve; hibajelentés: WI-FI szakasz (iwd, kernel, energiatakarékosság) — `docs/J5-lightburn-fajlok-wifi.md`; M8b: a Fúzió API leírása (`docs/api/`), `fusion` parancs `--json`-nal, leíró-sémák, feladat-protokoll — `docs/M8b-leiras-cli.md`
- **0.0.37 (m8d)**: Lézer állapot (Start → Műhely) — az első program kizárólag a Fúzió API-n át; akkumulátor az Asztal Rendszer kártyáján, a hibajelentésben és a `fusion power` parancsban — `docs/M8d-lezer-allapot.md`
- **0.0.38 (j6)**: a Programkezelő külön ablakban (fülek: Programkezelő, Programbolt); a Lomtár automatikus ürítése (Beállítások → Rendszer: ki / 7 / 30 / 90 nap), `fusion trash` — `docs/J6-programkezelo-lomtar.md`
- **0.0.39 (j7)**: Terminál: Ctrl+V / Ctrl+Shift+V beillesztés, Ctrl+Shift+C másolás, többsoros beillesztés; Printables „Open in PrusaSlicer” a Firefoxból (URL-séma, Linux-receptek) — `docs/J7-terminal-printables.md`
- **0.0.40 (j8)**: beépített kamera (Kamera program, Eszközök és kamera), Bluetooth (Beállítások → Bluetooth: párosítás, fejhallgató, egér, billentyűzet), papírnyomtatók (Beállítások → Nyomtatók: CUPS, driverless, PDF-nyomtató); `fusion cameras | bluetooth | printers` — `docs/J8-kamera-bluetooth-nyomtato.md`
- **0.0.41 (m9a)**: jogosultságok első lépése — `input` csoport ki, hibajelentés: JOGOSULTSÁGOK, Programkezelő: Védelem, leíró: `allow.files` / `allow.net` / `sandbox`, `fusion permissions` (Klipper és LightBurn változatlan) — `docs/M9a-jogosultsagok.md`
- **0.0.42 (j9)**: Kamera: élőkép szoftveres felületnél is (a Kamera mindig OpenGL-lel rajzol), jobb képminőség (a legjobb formátum 1280×720-ig) — `docs/J8-kamera-bluetooth-nyomtato.md`
- **0.0.102 (w2)**: **Próba-bejegyzés a boot menüben: „Fúzió — próba: Nouveau boost (magasabb GPU-órajel)”** (`nouveau.config=NvBoost=2`): a Nouveau a kártya boost-szintjéig emelheti a magórajelet (alapból a base-nál, 705 MHz-nél megáll); a memória marad 1600 MHz-en — a 0f szint (2800 MHz-es memória) a 7.0-s kernellel is lefagyott. Ha a próbával lefagy: a következő indítás a normál bejegyzéssel megy. `docs/W19-nouveau-boost.md`.
- **0.0.101 (w2)**: **Fusion Core — Process modul (C++), az utolsó a jóváhagyott sorrendben** (Power, Hardware → Network → Devices → Storage → Graphics → Process: mind kész): a processzor valódi kihasználtsága, memória, swap, átlagterhelés, folyamatok száma — mérés csak feliratkozó mellett (`Subscribe`, a hívó kilépésekor magától leiratkozik), és a folyamatlista hívásra (`Processes`); az **irányítópult Processzor-köre a valódi kihasználtságot mutatja** (eddig az átlagterhelés / magok számát), csak akkor mér, ha az irányítópult látszik; a Feladatkezelő folyamatlistája a Core-ból (Python-bejárás csak tartalék); `fusion.core.processes()`; teszt (9/9). `docs/W18-core-process.md`. Önteszt: `FUSION-CORE: … process=ok:<folyamatok>`.
- **0.0.100 (w2)**: **Fusion Core — Graphics modul (C++)**: a Hardware Layer döntése (kijelzőprofil, a meghajtó állapota — display.env), a grafikus kártyák (meghajtó, PCI-azonosító) és a kijelző-csatlakozók (csatlakoztatva-e, javasolt felbontás) a `/sys/class/drm`-ből — események: a udev drm-jelzései (monitor be / ki), inotify; `org.fusionos.Core.Graphics` (`Gpus a(sssb)`, `Outputs a(ssbbs)`, `ConnectedOutputs`, `Refresh`); a Shell **értesít külső kijelző csatlakoztatásakor / leválasztásakor**, és a fedél lecsukásakor xrandr-hívás nélkül tudja, van-e külső kijelző; teszt (7/7). GPU-órajel nincs (root kellene). `docs/W17-core-graphics.md`. Önteszt: `FUSION-CORE: … graphics=ok:<kijelzők>`.
- **0.0.99 (w2)**: **Javítás: az irányítópult akkuja és hőfoka** — a 0.0.94 óta (a C++ Core az alap) a Core a `GetAll` / `PropertiesChanged` értékeit kettős variánsban küldte (`<<true>>`); a Python-ügyfelek ezt kibontották, a Fusion.Core QML-modul nem, ezért az irányítópult „nincs akku” állapotban a „Hőfok” kört mutatta „—” értékkel (a ZBookon 0.0.95–0.0.98). Most egyszeres; regressziós teszt (`fusion-core-devices-test`: 10/10), és a `fusion core selftest` QML-próbája a C++-változattal, adatot is kér (a régi binárissal „hiba:nincs-adat”). `docs/W16-core-variant.md`.
- **0.0.98 (w2)**: **Hiányzó kernelmodulok vissza** (István: „a hőfokokkal valami nem stimmel”) — a 0.0.89-es 7.0-s kernelválogatásból kimaradt, amit a 6.8-ban a modules-extra hozott: a processzor hőmérője (`coretemp`, `x86_pkg_temp_thermal` — a „Hőfok” „–” volt), az SD-kártyaolvasó (`rtsx_pci`, `sdhci-pci`, `mmc_block`), az Intel MEI, az SMBus, a RAPL, a `hp_accel`, a Realtek-ethernet …; új: `KERNEL_MODULE_DIRS` (build.conf) — mappánként minden modul (hwmon, thermal, powercap, platform/x86, mmc, misc, i2c/busses, mfd, arch/x86/events, input, hid, net/ethernet): 1054 → kb. 2340 modul, +18 MB. **Build:** az Ubuntu-tükrök 404-ei ellen (a tükör mögötti szerverek egy része régi) az apt egy helyi, újrapróbáló proxyn át tölt (`build/lib/apt-retry-proxy.py`: a csomag 404-ét / 5xx-et új kapcsolattal legfeljebb 12-szer kéri), és ha így is elakad, az mmdebstrap legfeljebb háromszor fut (`build/lib/common.sh`, minden build-lépés). `docs/W15-kernelmodulok.md`.
- **0.0.97 (w2)**: **Fusion Core — Storage modul (C++)**: a kötetek (belső és cserélhető partíciók, a DATA; a Fúzió saját partíciói nélkül) a `/sys/block`-ból, a udev adatbázisából (címke, fájlrendszer) és a csatolásokból — események: a udev feldolgozott jelzései, a csatolások jelzése, a szabad hely percenként; `org.fusionos.Core.Storage` (`Volumes a(sssssttb)`, `Refresh`); a **Fájlok „Ez a gép” listája** ebből jön (az `lsblk` csak tartalék), csatolt kötetnél a szabad hellyel, és pendrive be / ki vagy csatolás után **magától frissül**; `fusion.core.volumes()`; teszt hamis /sys-szel és udev-adatbázissal (7/7). Build: a biztonsági frissítések is az `archive.ubuntu.com`-ról (a `security.ubuntu.com` 404-ei miatt; `FUSION_SECURITY_MIRROR`). `docs/W14-core-storage.md`. Önteszt: `FUSION-CORE: … storage=ok:<kötetek>`.
- **0.0.96 (w2)**: **Fusion Core — Devices modul (C++)**: az eszközszerepek (lézer, 3D nyomtató, minden `.role`) a `/dev/fusion` inotify-jelzéseiből, a csatolt meghajtók a csatolások változásának jelzéséből (`/proc/self/mounts`, POLLPRI) — a csatlakoztatás / leválasztás értesítései és az irányítópult eszközei már ebből jönnek, **megszűnt a Shell 2 mp-es eszköz-lekérdezése** (csak a fedél állapota marad 2 mp-es; tartalék, ha a Core nem érhető el); `org.fusionos.Core.Devices` (`Roles a(ssbs)`, `Media a(ss)`), teszt (9/9). **A gép Wi-Fi-gombja**: a 7.0-s képből hiányzó laptop-gombmodulok (`wireless-hotkey` — HP, `hp-wmi`, és általánosan: `intel-hid`, `intel-vbtn`, `thinkpad_acpi`, `ideapad-laptop`, `asus-nb-wmi`, `dell-wmi`, `dell-laptop`, `acer-wmi`) a képben; kikapcsoláskor „Wi-Fi kikapcsolva” értesítés. Javítás: a Core egy még nem ismert, üres listás tulajdonságot is közöl. `docs/W13-core-devices.md`. Önteszt: `FUSION-CORE: … devices=ok:<szerepek>`.
- **0.0.95 (w2)**: **Fusion Core — Network modul (C++)**: a Wi-Fi állapota az iwd jelzéseiből, a jelerősség az iwd jelerősség-ügynökéből, a címek és a vezetékes csatolók a kernel rtnetlink-jelzéseiből — a felső sáv és a Wi-Fi-értesítések már ebből frissülnek, **megszűnt a Shell 5 mp-es Wi-Fi-lekérdezése** (tartalék marad, ha a Core nem érhető el); `org.fusionos.Core.Network` a szerződésben, D-Bus-szabály az iwd ügynökhívásaihoz, teszt hamis iwd-vel (7/7). `docs/W12-core-network.md`. Önteszt: `FUSION-CORE: … network=ok:…`.
- **0.0.94 (w2)**: Fusion Core a ZBook-mérés után — **István döntése: a Core nyelve C++** (ez lett az alap megvalósítás; a Python tartalék), a modulok sorrendje jóváhagyva (Network → Devices → Storage → Graphics → Process); kevesebb ébresztés — a hőmérők listája egyszer, 5 mp-enként csak a fő hőmérők (processzor-csomag, GPU), 30 mp-enként mind (a mérés szerint a sysfs-olvasások ébresztettek, nem a kernel jelzései; mindkét megvalósításban); a `fusion core selftest` QML-próbája QtQuickkal (a képben a QtQml.Models nincs). `docs/W11-fusion-core.md` („0.0.94”).
- **0.0.93 (w2)**: **Fusion Core — az audit első lépése**: a szerződés (`docs/api/core.md`, `desktop/core/dbus/org.fusionos.Core.xml`: `org.fusionos.Core`, `.Power`, `.Hardware`; változás = `PropertiesChanged`, lekérdezés helyett) és **két megvalósítás ugyanarra**: Python (`desktop/core/fusiond.py`, Gio, Qt nélkül) és C++ (`desktop/core/cpp/`, Qt Core + D-Bus), mindkettő a kernel uevent-jelzéseire frissíti az akkut, a hőmérőket 5 mp-enként (jelzés csak 1 °C-nál); D-Bus-aktiválás + systemd felhasználói egység (`fusion-core.service`); **Fusion.Core QML-modul** (C++: `Power`, `Hardware` singletonok) — az irányítópult Rendszer kártyájának akkuja és hőfoka már ebből jön; új build-lépés: `build/fusion-build core` (chrootban, Qt 6.4); **mérés**: `fusion-core-bench` / `fusion core bench` (indulás, memória, ébresztések, késés → `~/fusion-core-meres.txt`); `fusion core [use python|cpp|selftest]`; szerződés-teszt: `tests/fusion-core-test.py` (mindkét megvalósítás, 17/17). **Magyar billentyűzet a mentőhéjban** (AltGr: `|` `\` `[` `]` `{` `}` `@` …, ő ű é á, QWERTZ; `tools/make-console-keymap.py`). `docs/W11-fusion-core.md`. Önteszt: `FUSION-CORE: python=ok:python cpp=ok:cpp qml=ok session=ok:python`.
- **0.0.92 (w2)**: **javítás: a 7.0-s kernellel a ZBook nem indult** („A rendszerkép partíciója nem található”) — a 0.0.91 hibakereső kiírása szerint egyetlen modul sem töltődött be: az initramfs modullistája üres volt. Ok: a 7.0-ban az `xhci-pci` a kernelbe épült; a build modulfeloldása (`build/steps/build.sh`) a `pipefail` miatt a nem talált modulnál csendben megszakadt (folyamat-behelyettesítésben, így a build sem állt meg), és üres listát adott — az `ahci` sem került be, a SATA-lemez nem látszott. Most a beépített modult átugorja, a feloldás hibája és az üres lista megállítja a buildet. Ellenőrizve a build beállításaival (`set -euo pipefail`): ahci, libahci, usb-storage, uas, hid, usbhid, hid-generic, erofs, overlay.
- **0.0.91 (w2)**: hibakeresés a 0.0.90 indítási hibájához (ZBook, 7.0-s kernel: „A rendszerkép partíciója nem található (FUSION_B)”): ha az init nem találja a rendszer partícióját, a képernyőre írja a kernelt, a be nem töltött modulokat (a hibaüzenettel), a betöltött modulokat, a látott lemezeket és partíciókat, a boot-lemezt és a kernelnapló lemez- / SATA-sorait (fényképezhető); a próba-indításnál Enterrel mentőhéj kérhető az újraindítás helyett. A letöltő (`build/fusion-build fetch`) 15 mp-enként kiírja, hol tart, akadásnál (2 percig 10 kB/s alatt) újrapróbál és folytat (a 166 MB-os 7.0-s modulcsomag letöltése a ZBookon megszakadt). QEMU-ban a 7.0-s kernel + az initramfs AHCI-lemezzel megtalálja a FUSION_A/B/DATA partíciókat — a ZBook-hiba oka még ismeretlen.
- **0.0.90 (w2)**: **saját színes ikonkészlet** (a látványterv szerint: erősebben lekerekített csempék színátmenettel, fényes felső résszel, fehér rajzolat finom árnyékkal — mind a 28 programikon, `tools/make-icons.py`; a programtárban a saját ikonok maguk a csempék), **rendszerfigyelő**: Feladatkezelő → **Teljesítmény** fül (processzor, memória + csere, hőmérséklet, lemez- és hálózati forgalom grafikonon, az utolsó 60 mp; szálankénti terhelés; `fusion-tasks --teljesitmeny`, Ctrl+Tab vált), **Beállítások → Hardver** (gép, firmware, processzor, memória, grafika meghajtóval és hőfokkal, kijelzőprofil, lemezek, hálózat, hangkártya + kodek, akku kapacitása, hőmérők, USB-eszközök); új API: `fusion.hwinfo` (`inventory()`, `Monitor`), `fusion hwinfo [monitor] [--json]`. `docs/W10-ikonok-hardver.md`. Önteszt: `FUSION-TASKS: PERF ok`.
- **0.0.89 (w2)**: **kernel 7.0** (az Ubuntu 24.04 HWE-kernele, 7.0.0-44; előtte 6.8.0-142), **a 470-es zárt NVIDIA-driver kikerült** (a 7.0-hoz nem fordul — István döntése: csak Nouveau; a régi „tartalék: NVIDIA 470” és „KMS nélkül” boot-bejegyzést a frissítő a lemezről is törli, a 0.0.86 óta minden indításkor újra létrehozott UEFI-bejegyzésekkel együtt), a kernelmodulok a letöltött csomagból egy alaplistával (`build/config/kernel-base-modules.list`; a 7.0-nak nincs külön modules-extra csomagja, az új HDA-kodeknevek), **Wine 12.0-rc2** (előtte 11.0; a két Fúzió-folt változatlanul illeszkedik), **a dokk automatikusan elbújik** (nem foglal helyet: a nagyított / teljes képernyős ablak a képernyő aljáig ér; ha egy ablak rálóg, a dokk eltűnik, az egeret a képernyő aljára húzva előjön; Beállítások → Asztal → Dokk: „Mindig látszik” is választható; `fusion-style set dock auto|fixed`). `docs/W9-kernel-wine-dokk.md`. Önteszt: `X11 … dock=0`, `ARCULAT … dock=auto`.
- **0.0.88 (w2)**: **arculat István látványterve szerint**: háttérkép (Ibolya hullám alapból, Óceán, Éjszaka, Egyszínű — saját, a `tools/make-wallpapers.py` rajzolja), **áttetsző „üveg” felső sáv, dokk, indító, programtár, felugrók** (csak ha a kompozitor fut; OpenGL-kompozitornál mögöttük elmosás, `dual_kawase`), alap kiemelőszín az ibolya (#8b7cf6), **nagyobb dokk** (64 px, 40 px-es ikonok, 78 px-es sáv), **programtár oldalsávval** (csoportok darabszámmal, színes, lekerekített négyzetes ikonalapok), **négy asztal 2×2-ben** (áttekintő rácsban; Ctrl+Alt+↑ / ↓ is), az irányítópult Rendszer kártyáján **kör alakú mérők** (processzor, memória, lemez, akku vagy hőfok); Beállítások → Asztal → Megjelenés: háttérkép-választó, elmosás; `fusion-style set wallpaper …`, `set blur be|ki`. Javítás: az áttetsző Shell-ablakok mélységpuffert kapnak (enélkül a Qt Quick a képeket eltakarta). `docs/W8-arculat.md`. Önteszt: `FUSION-M6: ARCULAT …`, `X11 … dock=78`, `DESKTOPS count=4`.
- **0.0.87 (w2)**: **COSMIC-szerű asztal, X11 + JWM marad** (István döntése: a COSMIC csak Waylanden fut, a Fúzió X11-en marad, de úgy nézzen ki): felső sáv (asztalok pöttyökkel, Programok, óra középen, tálcaikonok, kikapcsolás-felugró) + lent középen lebegő **dokk** (rögzített kedvencek és futó programok csoportosítva, pöttyök az ablakoknak; jobb gomb: ablakok, új ablak, rögzítés, sorrend, bezárás); **indító** középen (Super); **programtár** rácsban, csoport-fülekkel (Super+A); **asztalok áttekintése** kicsinyített képpel, ablakok áthúzásával (Super+W); **megjelenés**: picom kompozitor (lekerekített sarkok, árnyék, áttűnés; a mód a kijelzőprofilból: `session.compositor = glx|xrender|off`), 8 kiemelőszín és 3 sarok-lekerekítés minden Fúzió-programban és az ablakkereteken (Beállítások → Asztal → Megjelenés; `fusion-style`, `fusion.style`). A COSMIC-ból csak az ötlet, kód és kép nem. Mellette: a `fusion-gpu-clock` naplója egy sor, a valódi órajellel. `docs/W7-cosmic-asztal.md`. Önteszt: `FUSION-M6: X11 … top=34 dock=66`, `FUSION-M6: COSMIC`, `FUSION-M6: STYLE`.
- **0.0.86 (w2)**: **a Nouveau az alapértelmezett NVIDIA-driver, a 470 tartalék** (István döntése a 0.0.84–85 mérése alapján, `docs/W6-gpu-meres.md`): a Nouveau-profil priority 9 (a 470 elé), csak az NVK Vulkan-eszköz látszik (`session.vk_icd = nouveau_icd.json`), a GPU-órajel a bootkor és ébredés után a legfelső alatti szint (`gpu.pstate = below-top` → `fusion-gpu-clock.service`, `fusion-admin gpu pstate set below-top`; egy indításra: `fusion.gpu.pstate=off|<szint>`). Indítómenü: „Fúzió — tartalék: NVIDIA 470 (zárt driver)”. **NumLock** bekapcsolva indul (`numlockx`; Beállítások → Eszközök → Billentyűzet). Önteszt: `FUSION-M2: NUMLOCK on`, `FUSION-SETTINGS: NUMLOCK`.
- **0.0.85 (w2)**: **GPU-mérés: a legfelső Nouveau-órajel kipróbálható** — `fusion-admin gpu pstate set <legfelső> lefagyhat` (előtte `sync`), `fusion-gpumeasure --pstate 0f --risky` (10 mp figyelmeztetés). A 0.0.84 ZBookos eredményei (470: 1727/1718; Nouveau `0a`: 1037/442; a SolidCraft hengere csak a 470-nel esik szét): `docs/W6-gpu-meres.md`. A mérő „Ablakok” kérdése egyértelmű lett; a jelentés a saját mappába kerül.
- **0.0.84 (w2)**: **GPU-mérés: 470 vagy Nouveau + NVK** — a képben a Mesa Vulkan-meghajtói (`mesa-vulkan-drivers`: NVK, Intel, RADV, lavapipe; az Apple- és gfxstream-rész nélkül), a „mérés: Nouveau” profil Vulkanja a Mesa; a 470-es profil munkamenete csak az NVIDIA ICD-t látja (`session.vk_icd`, xinitrc: `VK_DRIVER_FILES`), ott nem változik semmi. Nouveau órajel-szint: `fusion-admin gpu pstate list|set <szint>|auto` (a legfelső szint tiltva). Mérőprogram: `fusion-gpumeasure` (glmark2, vkmark, hőfok, akku, kézi kérdések; `docs/W6-gpu-meres.md`). Önteszt: `FUSION-GPU: CHECK`.
- **0.0.83 (w2)**: **mentés törlése** — Beállítások → Mentés → Meglévő mentések: „Törlés…”, majd „Biztosan törlöd?” (`fusion-backup delete`, `fusion-admin backup delete`: csak a `<kötet>/FusionOS-mentes/fusion-data-…`, az egyetlen mentés nem törölhető). Önteszt: `FUSION-T3: DELETE-GUARD`.
- **0.0.82 (w2)**: **DOS-játékok** (`fusion-dos`, Start menü → Játékok): MS-DOS-játékok DOSBoxszal, Norton Commander-szerű felülettel — bal panel a játékok (`~/DOS-játékok`), jobb panel a Letöltések / Tárhely / pendrive; telepítés .zip / .7z / mappa → F5, az indító magától felismerve, Enter indít, a DOS-parancssor nem látszik (`docs/W2-dos-jatekok.md`). Memória — tömörített swap a memóriában (zram, zstd, a memória fele; `/etc/systemd/zram-generator.conf`, `vm.swappiness=180`), és ha mégis elfogy, az earlyoom a legnagyobb folyamatot (előbb a fordítót) állítja le, nem fagy le a gép (a SolidCraft fordítása 15 GB-on, swap nélkül lefagyasztotta a ZBookot). Önteszt: `FUSION-MEM`.
- **0.0.81 (w2)**: a Windows-programok Microsoft WebView2-je (Edge/Chromium) működik: Windows 10-ként a Wine-ban a GPU-folyamata újra és újra összeomlott, a WebView2 kilépett — az ElegooSlicer (Windows) beállító varázslója és kezdőlapja üres / fehér maradt; az fwr most minden programnak Windows 7-et jelent a `msedgewebview2.exe`-re (`AppDefaults`). ElegooSlicer-recept (`fwr/profiles/elegooslicer-windows.fwr`); az `fwr install` is a profil környezeti változóival fut.
- **0.0.80 (w2)**: a 3D nyomtató (Klipper, Moonraker, nginx) kikapcsolható: Beállítások → Nyomtató (Klipper) → Kikapcsolás (`fusion-admin printer on|off`, jelző: `/data/printer/disabled`, a frissítések után is marad); kikapcsolva a szolgáltatások nem indulnak, a soros port szabad, az Asztalon nincs nyomtató-kártya, az önteszt kihagyja. A rendszerképben az `avrdude` (AVR-lapok firmware-ének mentése, feltöltése).
- **0.0.79 (w2)**: a rendszerképben a `libglu1-mesa` és a `libmspack0t64`: az ElegooSlicer AppImage (és a többi Orca-alapú slicer) a rendszertől várja; nélküle „libGLU.so.1: cannot open shared object file” hibával nem indult. A munkamenetben `WEBKIT_DISABLE_DMABUF_RENDERER=1` (a fusion-webben eddig is): a WebKitGTK-s programok beágyazott weboldala (az ElegooSlicer beállító varázslója) a 470-es NVIDIA-n különben üres maradt.
- **0.0.78 (w2)**: **Frissítés a forrásból a Programkezelőben**: a saját forrásából épült program (SolidCraft, Vas & Króm, Ördögös Motoros) a telepítéskor feljegyzi a forrás mappáját és a fordító parancsát (`fusion-programs install … --from-source MAPPA --build PARANCS --version V`), és a Programkezelőben „Frissítés a forrásból” gombot kap: `git pull --ff-only`, a fordítás (a Fejlesztődobozban) és az újratelepítés, naplóval; commitolatlan módosításnál nem frissít (nem vész el semmi); `fusion-programs source <id>`: hány új commit van. A három projekt szkriptje csak akkor adja át a forrást, ha a Programkezelő már ismeri. Ellenőrzés: `docs/W2-forrasbol-frissites.md`.
- **0.0.77 (w2)**: **7z kicsomagolás, FusionAI: Pull a saját távoli ágról, Fordítás és telepítés**: a rendszerképben a `7zip` (`7z`); a Fájlkezelő a `.7z`-t is kibontja (Alt+F9) és megmutatja (F3), a célon kívülre mutató hivatkozás kimarad, jelszavas archívumnál érthető hibát ad (a RAR nincs benne); a FusionAI Pull gombja a saját, azonos nevű távoli ágat követő ágon is húz (pl. SolidCraft `fuzio` → `origin/fuzio`); új „Fordítás és telepítés” gomb a Projekt-beállítások fordító / telepítő parancsával (a `scripts/fuzio-build.sh`-t magától felismeri: a SolidCraftot a Fejlesztődobozban fordítja, a végén rákérdez a telepítésre, utána a Start menü az új változatot indítja). Ellenőrzés: `docs/W2-7z-kicsomagolas.md`, `docs/W3-fusionai.md` (6c).
- **0.0.76 (w2)**: **FusionAI: git pull gombnyomásra, kevesebb felesleges jóváhagyás, kiférő jóváhagyó ablak**: új „Pull” gomb (`git pull --ff-only`; a Projekt-beállításokban kérhető, hogy projektnyitáskor és új munkamenetnél magától fusson) — nem commitolt munka, más ág vagy eltérés esetén nem húz, csak szól, és kiírja, ha a `CLAUDE.md` / `docs/ATADAS.md` változott (a Claude is megkapja); kérdés nélkül futnak a csak olvasó parancsok (`git status/log/diff/show/for-each-ref`, `ls`, `cat`, `head`, `wc`, `grep`, csővel is), a `-c`, `--output`, `-o`, `--ext-diff` kapcsolóval, `&&`, `;`, átirányítás, `$( )`, fordított aposztróf, `find -exec` esetén továbbra is jóváhagyással; a projekten belüli titkos fájlok (`.dev.vars`, `.env*`, `*.pem`, `*.key`) olvasása tiltva (Read, Grep, Bash); a jóváhagyó ablak mindig kifér a gombjaival (az összefoglaló legfeljebb 3 sor); az induló utasítás „Fúzió”, a Tab-szabállyal, a ZBook/Fúzió-sorok csak a Fúzió repójában. Önteszt: `tests/classify_cases.py` (106 eset), `tests/ui_check.py`. Ellenőrzés: `docs/W3-fusionai.md` (6b).
- **0.0.75 (w2)**: **Kijelző ki gombbal és tétlenség után**: Start → kikapcsolás gomb → „Kijelző ki”, vagy Ctrl+Alt+K (és Beállítások → Rendszer → Energia → „Kijelző ki”) — a gép tovább fut, egérre / billentyűre visszajön; „Kijelző ki tétlenség után”: Soha / 5 / 10 / 15 / 30 / 60 perc (az X-kiszolgáló DPMS-e méri). Videó alatt nem kapcsol ki: a Fúzió Shell most fogadja az `org.freedesktop.ScreenSaver` ébren tartási kérését (Firefox, VLC, a Flatpak-portál; ha a program kilép, a kérés magától megszűnik), az mpv-félék XScreenSaverSuspend-jét az X maga tartja be; a Beállítások kiírja, mi tartja ébren. Új: `fusion.screen` (Fúzió API), `desktop/shell/screensaver.py`; a Start menü keresője a „fedél”, „kijelző”, „energia” szóra a Rendszer oldalt hozza. Ellenőrzés: `docs/W2-kijelzo-ki.md`.
- **0.0.74 (w2)**: **A mappák kezelője a Fájlkezelő**: a Firefox „Megnyitás mappában” (letöltések mappa ikonja) és minden `xdg-open <mappa>` a Fájlkezelőt nyitja — eddig „No Apps available” ablak jött, mert egyetlen program sem volt bejelentve a mappákra (`inode/directory`). Új: `desktop/files/fusion-files.desktop` és `/usr/share/applications/mimeapps.list` (a `rootfs/customize.sh` teszi a képbe); a Fájlkezelő a `file://` címet is érti, fájlnál a fájl mappájában indul (önteszt: STARTPATH).
- **0.0.73 (w2)**: **Gyorsabb Google Drive a Fájlkezelőben**: (1) a mappalisták a gyorsítótárban maradnak (`--dir-cache-time 1000h`; a Drive-on történt változást a 30 mp-es lekérdezés érvényteleníti) — eddig 30 mp után minden mappa megnyitása újra a Google-hoz fordult; (2) ha egy felhő-mappa listázása 0,25 mp-nél tovább tart, a Fájlkezelő nem akad meg: azonnal átvált („Betöltés a felhőből…”), a lista a háttérből érkezik, és ha közben továbbléptél, eldobja
- **0.0.72 (w2)**: az „Új változat a forrásból” takarítása a korábbi teljes buildek lemezképeit (`build/out/release/*.img`: `fusionos.img`, `fusionos-telepito.img`) is törli — ezek csak a `fusion-build all`-lal (mérföldkő) készülnek, a gombos frissítéshez nem kellenek; a mostani build közben készültekhez nem nyúl
- **0.0.71 (w2)**: **Rendrakás a Beállításokban** (viselkedés nem változott): az 1350 soros `fusion_settings_backend.py` oldalcsoportonként szétszedve a `desktop/settings/fusion_settings_parts/` alá (base, net, display, devices, programs, update, backup, system); a `fusion_settings_backend.py` csak összerakja őket, a régi neveken minden elérhető. Új őr: a Beállítások QML-je csak létező háttér-slotot hívhat — `fusion-settings --selftest` (`SLOTS … ok`) és a build (`customize.sh`) is ellenőrzi
- **0.0.70 (w2)**: **Automatikus heti mentés** a Tárhelyre (Beállítások → Mentés → „Hetente automatikus mentés a Tárhelyre”): a `fusion-backup-auto.timer` naponta egyszer (napközben, csak töltőn) megnézi, és ha a legutóbbi mentés 7 napnál régebbi, menti a DATA-t; közben a gép nem alszik el; a régi automatikus mentésekből a beállított számú (1–20, alapból 4) marad, a kézi mentésekhez nem nyúl; a végén értesítés. „Automatikus mentés most” gomb; `fusion-admin backup auto-get | auto-set on|off [n] | auto-now`. Leírás: `docs/W5-automatikus-mentes.md`. Az „Új változat a forrásból” ellenőrzése már indítás előtt szól, ha a Fejlesztődoboz nyitva van egy másik ablakban
- **0.0.69 (w2)**: **Új változat a forrásból** egy gombbal (Beállítások → Rendszerfrissítés; parancssorban `fusion-dev rebuild`): ellenőrzés (nem commitolt munka, a GitHubtól eltérő ág, szabad hely, töltő, Fejlesztődoboz) → git pull → fetch → rendszerkép → build a Fejlesztődobozban → a végén rákérdez a telepítésre; a régi .fupd-k közül a 3 legújabb marad; hiba esetén a napló a FusionAI-ba küldhető. A VirtualBox-os fejlesztői környezet (`vdi`, `vm`, `vm-start`) megszűnt, az `all` már nem készít VDI-t (a meglévőt az első gombos build törli)
- **0.0.68 (w2)**: FusionAI: modell- és erőfeszítés-választó a fejlécben — alapból **Opus 5.5, medium** (István); a változás a következő kéréstől él, a munkamenet folytatódik
- **0.0.67 (w2)**: Rendszerfrissítés: a .fupd-keresés nem lép be a Google Drive-ba és más csatolt kötetbe a saját mappán belül (a build-kimenet keresése a hideg rclone-gyorsítótárnál percekig várt — ZBook-mérés: a `~/*/build` glob 60 mp fölött); a csatolási pontokat a /proc/self/mounts-ból ismeri fel, stat nélkül
- **0.0.66 (w2)**: FusionAI: a fejlécben látszik, melyik modellel dolgozik a Claude Code (az első kérés után)
- **0.0.65 (w2)**: FusionAI: Visszavonás után a következő kéréshez megjegyzés kerül Claude-nak („a módosításokat visszavontad”), így nem állít elavultat a fájlokról
- **0.0.64 (w2)**: FusionAI: a **Visszavonás** a parancsokkal (Bash) végzett módosításokat is visszavonja — minden kérés előtt pillanatkép készül (azonos állapotnál nem új), a gomb arra áll vissza, és megmondja, ha valami (új fájl) megmaradt
- **0.0.63 (w2)**: FusionAI: a Commit ablak üzenet-javaslattal nyílik (a README új változatsorából, különben a módosított fájlokból) — átírható
- **0.0.62 (w2)**: Google Drive: indításkor csak akkor fut a `fusermount3 -uz`, ha a `~/GoogleDrive` tényleg csatolva van — eltűnik a naplóból a „entry … not found in /etc/mtab” zaj (a beragadt csatolás takarítása megmarad)
- **0.0.61 (w2)**: FusionAI 4. fázis — gombok: **Teszt** (a projekt tesztparancsa, a kimenet a Napló fülön), **Naplók** (munkamenet, rendszer, Fúzió-programok), **Kimenet → Claude** (a hiba elemzése), **Újraindítás** (a projekt saját parancsa, megerősítéssel), **Commit** (a te üzeneteddel, előtte pillanatkép; hiányzó Git-szerzőnél érthető hiba), **Push** (a feltöltendő commitok listájával, soha nem --force); Beállítások: projektenkénti teszt- és újraindító parancs (javaslat a projekt alapján); a FusionAI szabályai PreToolUse-horogként is — `docs/W3-fusionai.md`
- **0.0.60 (w2)**: **FusionAI** (Start menü → Rendszer): fejlesztőasszisztens a helyi Git-repókon a hivatalos Claude Code-dal, a saját Pro/Max bejelentkezéssel — beszélgetés folyamatos válasszal, projektválasztás, munkamenetek folytatása, jóváhagyás minden fájlmódosításhoz és parancshoz (commit, push, rendszer: kiemelten), a nem commitolt munkát eldobó Git-parancsok tiltva, pillanatkép a munkamenet elején és visszaállítás, diff; telepítés: `fusion-dev install claude` — `docs/W3-fusionai.md`
- **0.0.59 (w2)**: a processzor a táphoz igazodik: töltőn `performance` ütemező (a SolidCraft és a fordítás azonnal teljes órajelen fut), akkumulátoron `powersave`; a `/data/system/power.conf` `cpu=` sora (auto | performance | powersave) felülírja; `fusion-power cpu` mutatja
- **0.0.58 (w2)**: a saját betűtípusok a **LightBurnben** is: a Windows-programok betűit a registrybe is beírja az fwr (HKLM\…\Fonts) — a DirectWrite (a Qt 6-os programok, pl. a LightBurn 2.x betűlistája) csak onnan olvas, a Fonts mappát nem nézi; törléskor a bejegyzés is kikerül
- **0.0.57 (w1)**: **LightBurn 2.2** — a Windows rendszer-ICU-ja (icuuc.dll, icuin.dll, icu.dll; a Wine-ból hiányzik, a LightBurn 2.2.00 Qt6Core.dll-je nélküle el sem indult, c0000135) forrásból fordítva (`build/fusion-build icu`), az fwr a programok System32 mappájába teszi; a profil környezeti változói (`env.NÉV = érték`) — a LightBurn Qt WebEngine-je homokozó és GPU nélkül; a hibajelentésben a Windows-programok indítási naplója; **saját betűtípusok** (.ttf .otf .ttc .fon .fnt, zip-ből is): a Fájlokban dupla kattintás vagy jobb gomb → Betűtípus telepítése, illetve `fusion-fonts install|list|remove` — a Fúzió, a Linux-/Flatpak-programok és a Windows-programok (LightBurn: C:\Windows\Fonts) is látják
- **0.0.56 (e4)**: **altatás javítása** (ZBook, NVIDIA 470): az NVIDIA altató-szolgáltatásai (videómemória-mentés, nvidia-suspend/-resume) kikerültek — a 470-es driverrel beragadtak, a gép nem aludt el és sötét kijelzővel ébren maradt; a driver a kernel saját altatási útját használja. Altatás-napló és ébredés után a kijelző visszakapcsolása (system-sleep hook, akkor is, ha az altatás megszakadt). **Beállítások → Rendszer → Energia: fedél lecsukásakor** altatás / töltőn csak kijelző ki / csak kijelző ki (`fusion-power`, a DATA-n tárolva). Hibajelentés ALTATÁS: fedél-mód, tiltó zárak, kernel-altatási hibák
- **0.0.55 (e3)**: **ablakok igazítása** (a címsornál fogva a bal / jobb szélre húzva fél képernyő, a tetejére teljes, elhúzva vissza az eredeti méret; húzás közben kék keret mutatja), **vágólap-előzmények** (Ctrl+Alt+V, az utolsó 25 másolás, csak a memóriában), **képernyőkép** (Print Screen: teljes, Shift: terület, Alt: ablak → ~/Képek/Képernyőképek és a vágólap; `fusion-screenshot`), **gyorskereső**: a Start menü fájlokat is talál (saját mappa és Tárhely, ékezet nélkül is)
- **0.0.54 (e2)**: **két asztal** (panel: 1 | 2, Ctrl+Alt+← / →, Ctrl+Alt+1 / 2; ablak áthelyezése: tálcagomb jobb gomb vagy Ctrl+Alt+Shift+← / →); a Wine felugró ablaka nem jelenik meg új Windows-programnál (wineboot kijelző nélkül); altatás NVIDIA-val (videómemória mentése, nvidia-suspend/-resume), ALTATÁS szakasz a hibajelentésben; Rendszer csempe: a Tárhely szabad helye; Rendszerfrissítés: a .fupd-keresés a gyors helyekkel kezd, a pendrive-okat és a Tárhelyet a háttérben nézi; Start menü: Fúzió-verzió elöl
- **0.0.53 (e1)**: touchpad — koppintás = kattintás (2 ujj: jobb, 3 ujj: középső gomb), két ujjal görgetés (függőleges és vízszintes), gépelés közben tiltva; Beállítások → Eszközök → Touchpad (koppintás, görgetés: két ujjal / a szélén / ki, természetes irány, sebesség, ki-be), `fusion-touchpad`; a hibajelentésben a beviteli eszközök és a touchpad állapota
- **0.0.52 (r2)**: új név: **Fúzió** (korábban FusionOS) — a boot-menüben, a Telepítőben, a Beállításokban, az értesítésekben és a képfájlokban (`fuzio-<verzió>-pendrive.img.xz`); az UEFI-bejegyzés új neve „Fuzio” (a régi „FusionOS” bejegyzést is felismeri), a mérési bejegyzések „Fuzio meres - …” néven cserélődnek induláskor; a parancsok, mappák, a frissítés és a mentések változatlanok
- **0.0.51 (r1)**: Vas & Króm: a rajzolt (Gemini) motorok, Windows-változat (`windows/build-windows.sh`); tesztelői pendrive-képfájlok (`build/fusion-build images`); Programkezelő: hordozható Windows-program ZIP-ből; a rendszerkép újraépítése tartalom alapján dől el
- **0.0.50 (g3)**: Vas & Króm: a Gemini-rajzok feldolgozása (fényezés, lángok), új jelenetek
- **0.0.49 (g2)**: Vas & Króm — új motorrajzok (típusonként saját forma, részletes blokk, küllős / öntött kerekek), új jelenetek (garázs, kocsma, bontó, versenypálya), megbízhatóbb hangkimenet és `fusion-vaskrom --hangproba` — `docs/G2-vas-es-krom-grafika-hang.md`
- **0.0.48 (k2)**: Adatlemez (Lemezkezelő: egy belső lemez partíciója minden induláskor csatolva, `~/Tárhely` — a Mint lemeze), Fejlesztő terminál a Start menüben (Rendszer), a Rendszerfrissítés a saját build kimenetét (`build/out/release`) is megtalálja — `docs/K2-adatlemez.md`
- **0.0.47 (k1)**: kényelmi kiadás — jobb gombos szövegmenü minden szövegmezőben (Visszavonás, Kivágás, Másolás, Beillesztés, Törlés, Mindent kijelöl), új Terminál (LXTerminal a `fusion-terminal`-on át: jobb gombos Másolás / Beillesztés, fülek, Fusion-színek; az xterm tartalék marad), a tálcán a futó programok saját ikonjai (Programkezelő-ikon vagy az ablak `_NET_WM_ICON`-ja); a build a Fejlesztődobozban is fut — `docs/K1-kenyelem.md`
- **0.0.46 (f1)**: Fejlesztődoboz (Ubuntu 24.04 a DATA-n apt-tal, systemd-nspawn — a Fúzió buildje Mint nélkül), Beállítások → Indítás (UEFI-bejegyzések: alapértelmezett, egyszeri indítás, elárvult bejegyzések törlése) — `docs/F1-fejlesztodoboz-inditas.md`
- **0.0.45 (g1b)**: Vas & Króm: hang (kiszámolt motorhang a hengerszámhoz és a kipufogóhoz, kipörgés, lámpa, váltás; Garázs → Berúgás), pénz (kezdés $3000, mindig van olcsó felújítandó motor, szerelőmunka) — `docs/G1-vas-es-krom.md`
- **0.0.44 (g1)**: Vas & Króm — beépített motoros játék (garázs, Moto Apró, katalógus, bontó, kocsma, drag-verseny 402 m-en, a Király); Start menü → Játékok — `docs/G1-vas-es-krom.md`
- **0.0.43 (j10)**: Kamera: videófelvétel hanggal (MP4); Beállítások → Felhasználók (új felhasználó, jelszó, rendszergazda, automatikus belépés — fusion/fusion marad); apt: nem kell — `docs/J10-video-felhasznalok.md`
- **Google Drive** (Start → Google Drive): rclone-csatolás a `~/GoogleDrive` mappába, a Fájlkezelőben kötetként;
  bejelentkezés a böngészőben (`fusion-drive`). **Ébren tartás**: amíg lézer / nyomtató csatlakozik, a gép nem
  alszik el (a fedél lecsukására sem), és az USB-juk nem altatható. Ellenőrzés: `docs/M6i-drive-ebrenlet.md`
- **Hang**: PipeWire (PulseAudio-felülettel, a Flatpak-programoknak is), WirePlumber; a panelen hangerő-felugró,
  hangerő-billentyűk, Beállítások → Hang, `fusion-sound`
- **Irányítópult** az asztalon: lézer, 3D nyomtató (Klipper, nyomtatás állása, hőmérsékletek), hálózat,
  rendszer, meghajtók, programok — Beállítások → Asztal
- **Fúzió Programkezelő** (Start → Programkezelő; `fusion-programs`, `fusion-run`): minden program egy
  leírás a DATA-n (`/data/programs/<id>/program.fusion`) — telepítés fájlból (Windows .exe/.msi, AppImage,
  Linux-archívum, Flatpak) és a Flathubról, eltávolítás, frissítés, Start menü, ikon, fájltársítás,
  Windows-programoknál eszköz-hozzáférés (COM3 lézer, COM4 nyomtató). A Linux-programok fő formátuma a
  **Flatpak**; a Windows-futtató ma az fwr (kísérleti M4-megoldás). Ellenőrzés: `docs/M6f-programkezelo.md`,
  terv: projekt → `claude/Programkezelo-architektura.md`, mérés: `docs/M6c-programkezelo-meres.md`
- **Kötetek**: a cserélhető meghajtók (USB, SD) bedugáskor a `/run/media/<címke>` alá csatolódnak
  (FAT32, exFAT, NTFS, ext4); a belső lemezek kérésre (Fájlkezelő → meghajtó). A rendszerműveletek
  a szűk jogú `fusion-admin` segéden át mennek (sudo szabály csak erre).

## Telepítés az SSD-re és frissítés (a DATA megmarad)

- `sudo build/fusion-build install /dev/sdb --internal --data-from /media/$USER/FUSION_DATA --wifi-file ~/Fusion/wifi.conf`
  — első telepítés belső lemezre (a ZBook optikai helyén lévő SSD), a pendrive DATA-jának átvételével
- `sudo build/fusion-build update /dev/sdb` — rendszerfrissítés: ESP + A slot újraírva, a DATA
  (LightBurn, Wi-Fi, nyomtató-adatok) megmarad
- a fusion-init a boot-lemezről veszi a slotot és a DATA-t (systemd-boot `LoaderDevicePartUUID`),
  így több Fúzió-lemez (SSD + pendrive) sem keveredik

Részletek: `docs/SSD-telepites.md`.

## M5 — Klipper (3D nyomtató)

A Klipper és a Moonraker **rendszerszolgáltatás** (`fusion-klipper`, `fusion-moonraker`), a webes
felületet nginx szolgálja ki: **Fluidd** a 80-as, **Mainsail** a 81-es porton (a választás használat után).
A Klipper-gazdaprogram ugyanarra a commitra van rögzítve, mint a Minten (`v0.13.0-770-gce7002be`), így a
nyomtató MCU-ját nem kell újraflashelni. A nyomtató az M3 eszközréteg `printer` szerepe
(`/dev/fusion/printer`); bedugáskor a Klipper magától újracsatlakozik. Adatok: `/data/printer`.

- `fusion-printer` — állapot, webcímek; `fusion-printer ui [fluidd|mainsail]` — a felület saját ablakban
- `sudo fusion-printer import <printer.cfg>` — meglévő konfiguráció átvétele (serial és gcodes útvonal átírva)
- a Python-környezet build-chrootban készül, rögzített requirements-ből (`build/steps/printer.sh`)
- a QEMU-teszt a Klipper „Linux MCU”-jával (szoftveres MCU) viszi végig a láncot: Klipper ready, G-kód, makrók, mindkét felület

Kézi ellenőrzés: `docs/M5-ellenorzes.md`.

## M4 — cél és a jelenlegi megvalósítás

**Követelmény:** a Windows-os LightBurn x64 fusson a Fúzió alatt, és a valódi GRBL
lézervezérlőt USB-n keresztül **COM3**-ként érje el.

| Réteg | Mi ez | Státusz |
| --- | --- | --- |
| USB/hardverréteg (M3) | `/dev/fusion/laser` a lézer szerephez kötve | Fúzió-rész, lezárva |
| COM3 → `/dev/fusion/laser` | a Windows-program portja a Fusion szerepre mutat | M4-követelmény |
| `fwr` + profil (`fwr/profiles/lightburn.fwr`) | a program indítása, portok, meghajtók egy helyen | M4 proof-of-concept |
| **Wine 11.0 (WoW64), forrásból** + `fwr/wine-patches/` | a Windows-program tényleges futtatója | **kísérleti M4-megoldás — nem a Fúzió végleges architektúrája** |

Használat (M4 PoC):
- `fwr install lightburn <telepítő.exe>` · `fwr launch lightburn` · `fwr list` · `fwr check`
- a futtatókörnyezet a DATA-n: `/data/fwr/<program>/`; napló: `~/.local/share/fusion/fwr/<program>.log`
- a program csak a profil COM-portjait látja (a kísérleti Wine-javítás kikapcsolja a Wine
  automatikus portkeresését), a `SERIALCOMM` ebből töltődik ki
- meghajtók: `C:` (a környezet) és `P:` = `~/Projektek`; a Linux-fájlrendszer (`Z:`) nem látszik
- `fwr check`: tesztprogramok (`fwr/tools/`) — SERIALCOMM, COM3 megnyitása és írása
  (GRBL-megjegyzéssel, a gép nem mozdul), OpenGL-renderelő

**Wi-Fi** (Intel Wireless 7260, `iwlwifi`): `fusion-wifi list` · `fusion-wifi connect "<hálózat>"` ·
`fusion-wifi`. A kapcsolódást az iwd végzi, a címet a systemd-networkd adja; a megjegyzett
hálózatok a DATA-n maradnak. A vezetékes kapcsolat, ha van, elsőbbséget kap. (iwd: jelenlegi
megoldás; a NetworkManager/iwd végleges döntése a Fúzió Desktop felületével együtt.)

Kézi ellenőrzés: `docs/M4-ellenorzes.md`.

## Mit tud az M3 (lezárva)

- A **Fusion eszközréteg** (`fusion-devd`) a soros eszközöket szerephez köti, és stabil nevet
  ad nekik a ttyUSB-sorszámtól és a bedugási sorrendtől függetlenül:

  | Szerep | Eszköz (Phase 0b) | Azonosítás | Név | Kinek |
  | --- | --- | --- | --- | --- |
  | Lézer (GRBL) | CH340 1a86:7523, nincs sorozatszáma | USB-port szerint | `/dev/fusion/laser` | LightBurn → COM3 (M4) |
  | 3D nyomtató (Klipper) | CP2102 10c4:ea60 | sorozatszám szerint | `/dev/fusion/printer` | Klipper (M5) |

- Az első illeszkedő eszköz automatikusan megkapja a szabad szerepet; a hozzárendelés
  az `/etc/fusion/devices.conf`-ba kerül (a DATA-n megmarad).
- A bejelentkezett felhasználó root nélkül megnyitja az eszközöket (udev `uaccess`).
- Kihúzás és visszadugás után az eszköz ugyanazzal a névvel tér vissza.
- `fusion-devices`: szerepek, csatlakozás, ki használja a portot, szerep nélküli eszközök;
  `sudo fusion-devices assign laser ttyUSB0` — áthelyezés (pl. másik USB-port);
  `sudo fusion-devices forget <szerep>`.
- Adatvezérelt: a szerepeket a `devices/roles/*.role` fájlok írják le (USB-azonosítók,
  azonosítási mód, Windows COM-port); a kódban nincs eszközspecifikus ág.
- A soros driverek (ch341, cp210x, ftdi_sio, pl2303, cdc-acm) a `linux-modules-extra`-ból
  kerülnek a képbe, csak ezek (`build.conf`: `EXTRA_MODULES`). ModemManager / brltty nincs.

Kézi ellenőrzés: `docs/M3-ellenorzes.md`.

## Mit tud az M2

## Mit tud az M2 (lezárva)

- A Fúzió a **Fúzió Desktopra** indul: a tty1-en automatikus belépés (`fusion`),
  majd X11 + ideiglenes ablakkezelő (**JWM**, a Fúzió Shell az M6-ban váltja) és egy
  terminál a hardverprofillal.
- **NVIDIA 470.256.02** (Kepler, Quadro K1100M): a kernelmodul a buildben fordul a rögzített
  kernelhez, eldobható build-chrootban; a rendszerképbe csak a kész modulok és a
  felhasználói könyvtárak (GL/GLX/EGL/Vulkan, Xorg-driver, `nvidia-smi`) kerülnek.
- A grafikus szerver beállítását a **Fúzió Hardware Layer** adja a hardverprofilból:
  modulparaméterek (pl. `nvidia-drm modeset=1`), Xorg-driver, modulútvonal, Xorg root-jog.
  Virtuális gépen és ismeretlen grafikán Mesa (llvmpipe) / modesetting.
- Magyar billentyűzet a grafikus felületen is.
- Az M1 alaprendszere változatlan: csak olvasható EROFS rendszerkép, a változások a
  FUSION_DATA-ra kerülnek, magyar nyelv, hálózat, tiszta leállítás.

A boot menüben a Fúzió és a diagnosztika mellett fejlesztői **mérési bejegyzések** is
vannak (KMS nélkül, Xorg root-joggal, szöveges konzol) — `build.conf`: `BOOT_MEASURE_ENTRIES`.

A kézi ellenőrzés és a nyitott döntésekhez tartozó mérések: `docs/M2-ellenorzes.md`.

Fejlesztői bejelentkezés: **fusion / fusion** (sudo joggal). A root zárolva.

## Gyors kezdés (a ZBookon, a Linux Mintben)

```bash
build/fusion-build deps --install     # egyszer (új függőség: mmdebstrap, erofs-utils)
build/fusion-build all                # először ~6–8 perc (NVIDIA modul fordítása); sudo jelszót kér

sudo build/fusion-build usb /dev/sdX                   # pendrive / SD-kártya USB-olvasóban
```

Ha a letöltés „Unable to locate package” hibát ad: `sudo apt update`.

## Parancsok

| Parancs | Mit csinál |
| --- | --- |
| `deps [--install]` | build-függőségek ellenőrzése / telepítése |
| `fetch` | Ubuntu 6.8.0-142 kernel + modulok, busybox, konzolfont, NVIDIA 470 csomagok (root nélkül, SHA256-tal) |
| `drivers` | NVIDIA 470 kernelmodul fordítása a rögzített kernelhez (root; az `all` magától hívja) |
| `wine` | kísérleti M4-futtató: Wine 11.0 (WoW64) fordítása (root; első alkalommal ~1 óra; az `all` magától hívja) |
| `rootfs [--force]` | a Fúzió rendszerkép (EROFS) — root kell; az `all` sudo-val hívja, ha a forrás változott |
| `build` | két initramfs + két UKI (Fúzió, diagnosztika) + ESP |
| `image` | GPT lemezkép: ESP, A slot (rendszerkép), B (üres), DATA |
| `all` | fetch + drivers + wine + rootfs + build + image + telepítő-lemezkép (a teljes készlet, mérföldkő-kiadáshoz) |
| `test` | automatikus EFI boot-teszt QEMU + OVMF alatt (lásd lent) |
| `usb <eszköz>` | felírás pendrive-ra / USB-s kártyaolvasóba (root) |
| `clean` | build/out törlése |

## Rendszerindítás

```
UEFI → systemd-boot (ESP) → UKI: kernel 6.8.0-142 + fusion-init (initramfs)
  fusion-init:
    1. lemez- és USB-modulok (ahci, xhci-pci, usb-storage, uas, erofs, overlay)
    2. slot a kernel parancssorából: fusion.slot=A
    3. FUSION_A (GPT-név szerint) → EROFS, csak olvasható → /
    4. FUSION_DATA → /data (ext4)
    5. gyökér = overlay (alul a rendszerkép, felül /data/overlay/root)
       /usr  = a rendszerkép /usr-je, csak olvasható
    6. switch_root → systemd
  systemd → fusion-hardware.service (Hardware Layer: driver + Xorg-beállítás)
          → getty@tty1 (automatikus belépés) → fusion-session → Xorg + JWM (Fúzió Desktop)
```

Hiba esetén a fusion-init érthető magyar üzenettel és mentőhéjjal áll meg.

## Lemezelrendezés

| Partíció (GPT név) | Pendrive (16 GB) | VM-image | Tartalom |
| --- | --- | --- | --- |
| FUSION_ESP | 512 MiB | 512 MiB | systemd-boot, UKI-k |
| FUSION_A | 4 GiB | 4 GiB | rendszerkép (EROFS, ~100 MB) |
| FUSION_B | 4 GiB | 4 GiB | a második rendszer-slot (A/B frissítés, M7) |
| FUSION_DATA | a maradék | 1 GiB | a gyökér írható rétege (/etc, /var, /home …) |

## A pendrive-író biztonsága

A `usb` lépés csak akkor ír, ha: teljes lemezt kapott (nem partíciót), az eszköz USB-n
csatlakozik, 10–256 GiB közötti, nincs rajta a futó rendszer, és a felhasználó begépeli
az eszköz nevét. A rendszerkép felírása után **visszaolvasással ellenőrzi** a slotot
(gyorsítótár ürítése után), így egy hibás vagy hamis kapacitású pendrive azonnal kiderül.

## Fúzió Hardware Layer

`hardware/fusion-hwprobe` + `hardware/profiles/*.profile`

Általános, adatvezérelt azonosítás PCI-osztály, gyártó- és eszközazonosító alapján;
a kódban nincs gép- vagy hipervizor-specifikus ág. Új hardver = új profilfájl.

- `--apply`: a kiválasztott profil `display.kernel_modules` moduljait betölti, a
  `display.module_options` paraméterekkel (ezek a `/run/modprobe.d`-be is kerülnek), és
  ellenőrzi, hogy a driver átvette-e az eszközt.
  Állapot: `loaded` / `none` / `missing` / `failed` (nem tölthető be, vagy nem vette át az eszközt).
- Xorg-beállítás a profilból: `display.xorg_driver`, `display.xorg_module_path`,
  `display.xorg_root_rights` → `/run/fusion/hardware/xorg-display.conf`, `Xwrapper.config`.
- Kernel parancssori felülírás (mérésekhez): `<modul>.<param>=…` (pl. `nvidia-drm.modeset=0`),
  `fusion.xorg.root=yes|no|auto`, `fusion.desktop=0` (nincs grafikus felület).
- `--status` / `fusion-hwinfo`: a legutóbbi eredmény emberi nyelven.
- A kijelződriverek udev-es automatikus betöltése tiltva (`/etc/modprobe.d/fusion-display.conf`).

| Profil | Illeszkedik | Driver |
| --- | --- | --- |
| `nvidia-nouveau` | 10de:* (minden NVIDIA; 0.0.86 óta az alap) | nouveau, Xorg: modesetting, Vulkan: NVK, órajel: a legfelső alatti szint |
| `nvidia-kepler-470` | 10de:0ff6 (Quadro K1100M) | nvidia 470 — tartalék, csak az indítómenü „tartalék: NVIDIA 470” bejegyzésével; (+ nvidia-drm modeset=1), Xorg: nvidia, root nélkül |
| `vmware-svga` | 15ad:0405 (VirtualBox VMSVGA) | vmwgfx, Xorg: modesetting |
| `virtualbox-vga` | 80ee:beef | vboxvideo |
| `intel-kms` | 8086:* | i915 |
| `generic-kms` | bármely PCI grafika | — (firmware framebuffer) |
| `firmware-fb` | nincs PCI grafika | — |

Tesztek: `sh tests/hwprobe-test.sh` (43 eset, hamis sysfs-sel, modulkezelővel és kernel parancssorral),
`sh tests/devices-test.sh` (21 eset: automatikus hozzárendelés, port / sorozatszám, jelölt,
egyszerre bedugott eszközök, assign, forget).

## Automatikus teszt (`build/fusion-build test`)

QEMU + OVMF, KVM nélkül is (lassabb). A Fúziót háromféleképp indítja
(std VGA + SATA, VMware SVGA + SATA, std VGA + USB-pendrive), és a soros konzolon ellenőrzi:
systemd „running”, gyökér-overlay, /usr csak olvasható (EROFS), /data ext4, A slot,
hardverprofil és driver, getty, magyar locale és billentyűzet, `fusion` felhasználó,
machine-id, nincs hibás szolgáltatás; std VGA-n a Fúzió Desktopot is (Xorg, OpenGL,
ablakkezelő, magyar kiosztás az X-ben). Az std + SATA futásban egy emulált USB-soros eszköz
(FTDI) is van: `/dev/fusion/laser` létrejön, a `fusion` felhasználó root nélkül megnyitja,
és a teszt a QEMU monitorán át **kihúzza és visszadugja** — a név ugyanúgy visszatér.
A Wi-Fi-t virtuális rádiókkal (`mac80211_hwsim`) teszteli: az egyik hozzáférési pont, a másikról
a `fusion` felhasználó jelszóval kapcsolódik (`fusion-wifi connect`).
Ugyanitt egy háromkötetes emulált USB-pendrive (FAT32, exFAT, NTFS) automatikus csatolását, írhatóságát
és a biztonságos eltávolítást is ellenőrzi; std VGA-n a Fúzió Desktopot (panel, Start menü, értesítés
a D-Buson, a Fájlkezelő műveletei és ablaka, a Beállítások oldalai és ablaka).
Ugyanebben a futásban az `fwr check` is lefut: a Windows-program csak a COM3-at látja a
SERIALCOMM-ban, megnyitja, és a kiírt sor megérkezik az emulált eszközre; az OpenGL a Wine-on
át működik. Ezen felül a mérési és a diagnosztikai bejegyzést is elindítja.

Megjegyzés: QEMU `-vga vmware` alatt a vmwgfx nem veszi át az eszközt („unsupported
hypervisor”) — a Hardware Layer ezt `failed`-ként jelzi, és ott a teszt grafikus felületet
nem vár. A VMSVGA támogatott környezete a VirtualBox.

## Tárolószerkezet

```
build/        fusion-build, lépések (steps/), konfiguráció (config/)
rootfs/       a rendszerkép: csomaglista, testreszabás, Fúzió fájlok (overlay/)
hardware/     Fúzió Hardware Layer: fusion-hwprobe + profilok
devices/      Fusion eszközréteg: fusion-devd (fusion-devices) + szerepek (roles/)
fwr/          M4 PoC: fwr, profilok, diagnosztikai Windows-programok; wine-patches/ = kísérleti
desktop/      M6: Fúzió Desktop — lib/ (közös Python), qml/FusionUI (téma, elemek), icons/, shell/, files/, settings/
printer/      M5: fusion-printer, szolgáltatások, Moonraker- és nginx-beállítás, alapkonfiguráció (defaults/)
initramfs/    fusion/init (Fúzió), m0/init (diagnosztika)
tests/        automatikus tesztek
tools/        fusion-hardware-discovery.sh (Phase 0)
docs/         ellenőrzőlisták
```

## Ismert korlátok (M2)

- Mért döntések (ZBook, 2026-09-27): `nvidia-drm.modeset=1`, Xorg root-jog nélkül
  (`docs/M2-ellenorzes.md`, C). Tartalék bejegyzések a boot menüben.
- NVIDIA csomagforrás: a `470-server` sorozat (a sima `-470` a noble-updates-ben már a
  535-ös driverre mutató átmeneti csomag, az nem támogatja a Keplert).
- A DATA fájlrendszer-ellenőrzése (fsck) még nincs az initramfs-ben.
- A gyökér-overlay felső rétegének frissítéskori kezelése: M7 (A/B frissítés).
- `loader.conf`: `editor yes` — fejlesztői beállítás, később kikapcsol.

## Licenc

A Fúzió forrása **MIT-licenc** alatt szabadon használható, módosítható és terjeszthető, a forrás
megjelölésével (a `LICENSE` fájl szerzői jogi sorának megtartásával). A kész rendszerképekben lévő külső
programokra (Linux, Ubuntu-csomagok, Qt, Wine, NVIDIA-illesztő …) a saját licencük vonatkozik.
A Vas & Króm motorrajzai AI-generáltak — `desktop/games/vaskrom/art-src/OLVASSEL.md`.

## Letöltés tesztelőknek

A kész, pendrive-ra írható képfájlok (Rufus / balenaEtcher) és a Vas & Króm Windows-változata a
[Releases](https://github.com/dobosistvanhun-art/Fuzio/releases) oldalon vannak.
