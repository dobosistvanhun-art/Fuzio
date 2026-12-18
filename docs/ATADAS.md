# Átadási napló (ZBook ⇄ claude.ai)

Kétirányú napló: a helyben (FusionAI / Claude Code) és a webes Claude-dal (claude.ai) végzett munka összefoglalója,
hogy a másik oldal folytatni tudja. Mindkét oldal ide ír; a legfrissebb felül. A FusionAI a munkamenet elején a
legfelső bejegyzéseket olvassa el. Szabály: `CLAUDE.md` → „Átadás”.






## 2026-12-18 — 0.0.102: próba-bejegyzés — Nouveau boost
- István: a kernelcsere óta melegebb a gép, többet megy a hűtés; mérés (üresjárat): CPU 36–39 °C, C7s ~95 %, a
  processzor töltőn „performance” (intel_cpufreq, passzív) — a „schedutil”-javaslatot elhalasztotta („egyelőre
  marad, nekem kell a teljesítmény”); akkun a „powersave” passzív módban a legkisebb órajel (ismert, nyitott).
- GPU: a 0f szint (memória 2800 MHz) a 7.0-s kernellel is lefagyott (fusion-gpumeasure --pstate 0f --risky).
  Köztes szint nincs (a nouveau csak a VBIOS-szinteket ismeri: 07, 0a, 0f). A 2015-ös GDDR5-javítás (Karol Herbst,
  Linux 4.4) már benne van a kernelben.
- Kész: `rootfs/overlay/usr/lib/fusion/boot/measure-entries` — „Fúzió — próba: Nouveau boost” (`nouveau.config=
  NvBoost=2`: a magórajel a boost-szintig, a memória marad); a frissítő a lemezen is pótolja.
  `docs/W19-nouveau-boost.md`.
- **Nem próbált:** hogy a K1100M VBIOS-ában van-e boost-szint, és stabil-e.
- A Wine 12-es frissítésbe megy még: `rtkit`, a `hp_bioscfg` kihagyása (István, 2026-12-17).

## 2026-12-17 — 0.0.101: Fusion Core — Process modul (C++), a Core-sorrend vége
- István (06:54): „mehet az utolsó modul”.
- Kész: `desktop/core/cpp/process.{h,cpp}` (/proc; mérés csak feliratkozó mellett, 3 mp; `Processes()` hívásra),
  szerződés + leírás; az irányítópult Processzor-köre a valódi kihasználtság (feliratkozás csak látható irányítópult
  mellett); a Feladatkezelő folyamatlistája a Core-ból (tartalék: a saját /proc-bejárás, 60 mp-es újrapróba);
  `tests/fusion-core-process-test.py` 9/9; önteszt `process=ok:…`. `docs/W18-core-process.md`.
- A Core mind a hét modulja kész (Power, Hardware, Network, Devices, Storage, Graphics, Process).
- **Nem próbált:** a ZBookon (az irányítópult köre terhelés alatt, a Feladatkezelő), QEMU.

## 2026-12-16 — 0.0.100: Fusion Core — Graphics modul (C++)
- István (21:08): „Csináld meg a következő feladatot, aztán commit és push” — a sorrendben a Graphics.
- Kész: `desktop/core/cpp/graphics.{h,cpp}` (display.env + /sys/class/drm; udev drm-jelzések, inotify), szerződés +
  leírás, a Shell: külső kijelző be / ki értesítés, a fedélnél a kijelzők száma a Core-ból (xrandr csak tartalék),
  `tests/fusion-core-graphics-test.py` 7/7, önteszt `graphics=ok:…`. `docs/W17-core-graphics.md`.
- **Nem próbált:** a ZBookon (valódi monitor be / ki, a nouveau sysfs-e), QEMU.
- Következő a sorrendben: Process (az utolsó modul).

## 2026-12-16 — 0.0.99: az irányítópult akkuja és hőfoka (kettős variáns a Core-ban)
- ZBook a 0.0.98-cal (István, 20:55): **coretemp megvan** (Package 53 °C, magok 51–53 °C), **pendrive, SD rendben**;
  az acpitz temp3/temp4 állandó 85 °C (BIOS-zóna). De az irányítópulton „Hőfok —”, és nincs Akku-kör.
- Ok: a C++ fusiond a `GetAll` és a `PropertiesChanged` a{sv}-jébe QDBusVariant-ot tett → kettős variáns; a Python-
  ügyfelek (Gio, PyQt6) kibontották, a Fusion.Core QML-modul nem → Power.hasBattery = false, cpuTemp = 0. 0.0.94 óta
  (akkor lett a C++ az alap). Javítás: `desktop/core/cpp/fusiond.cpp` (2 sor). Teszt: a kép QML-moduljával és a
  hamis akkuval a CoreBridge: előtte hasBattery false / cpu 0, utána true / 53; `fusion-core-devices-test` 10/10 (a
  régi binárissal piros); a `fusion core selftest` QML-próbája most a C++-szal fut és adatot kér.
- **Nem próbált:** a ZBookon.

## 2026-12-16 — 0.0.98: hiányzó kernelmodulok (hőmérők, kártyaolvasó …)
- István (0.0.96, Hardver oldal): acpitz temp3/temp4 85 °C, a „Hőfok” „–”; kérdés: lassul-e tőle a gép.
- Ok: a 0.0.89-es modul-alaplista a 6.8-as linux-modules csomagból készült — ami a 6.8-ban a modules-extra-ban volt
  (coretemp, x86_pkg_temp_thermal, rtsx_pci, sdhci-pci, mmc_block, mei_me, i2c-i801, lpc_ich, intel_rapl_msr,
  intel_cstate, hp_accel, r8169 …), az 0.0.89 óta nincs a képben. Javítás: `KERNEL_MODULE_DIRS` (build.conf,
  `build/steps/rootfs.sh`): mappánként minden modul. Szimulálva a 7.0-s fán: 2339 modul, 58 MB (előtte 1054 / 40 MB).
- A ZBookon a build az `archive.ubuntu.com`-on is 404-et kapott (a tükör mögötti szerverek egy része még régi; ugyanaz
  a kérés máshol 200). Javítás: `build/lib/common.sh` — `mmdebstrap` burkoló: `Acquire::Retries "5"`, és „Failed to
  fetch” esetén legfeljebb 3 teljes futás. A felhőben a Core-build közben ugyanez a 404 jött (4 csomag), az apt
  újrapróbálása megoldotta: siker. A 3-szoros futás hamis mmdebstrap-pal kipróbálva.
- A ZBookon a rendszerkép-lépés így is elakadt (az apt a 404-et NEM próbálja újra — a felhőben a teljes újrafutás
  mentette meg; csomagonként ~25 % 404 mellett 3 teljes futás kevés). Javítás: `build/lib/apt-retry-proxy.py` —
  helyi proxy (127.0.0.1), a csomag 404-ét / 5xx-et új kapcsolattal 12-szer kéri; az apt ezen át tölt
  (`Acquire::http::Proxy`), a forráslista nem változik, a beállítás a végén kikerül a célrendszerből. Kipróbálva: hamis
  tükörrel (2× 404 → 200, egy kapcsolaton több kérés), valódi mmdebstrap-pal (minbase, 83 kérés), a teljes Core-build.
- **Nem próbált:** a ZBookon (coretemp-érték, SD-kártya), a teljes rendszerkép-build.

## 2026-12-16 — 0.0.97: Fusion Core — Storage modul (C++)
- ZBook a 0.0.96-tal: **minden működik** (István, 18:24; előtte egy átmeneti Ubuntu-hiba: a python3.12 biztonsági
  frissítés közzététele közben 404 a security.ubuntu.com-on — később magától rendben lett).
- Kész: `desktop/core/cpp/storage.{h,cpp}` (/sys/block + udev-adatbázis + csatolások; a udev feldolgozott jelzései,
  POLLPRI), szerződés + leírás, `fusion.core.volumes()`, a Fájlok „Ez a gép” listája a Core-ból (magától frissül),
  teszt 7/7, önteszt `storage=ok:…`. `docs/W14-core-storage.md`.
- **Nem próbált:** a valódi udev-jelzések és lemezek a ZBookon, QEMU.
- A ZBookon a 0.0.97 buildje ugyanazon a 404-en akadt el (a Core chrootja is a security.ubuntu.com-ról töltött; 3 óra
  múlva is 404). Javítás: `build/steps/rootfs.sh` — a `noble-security` a fő tükörről (`archive.ubuntu.com`), felülírható:
  `FUSION_SECURITY_MIRROR`. A felhőben a Core-build így lefutott.
- Következő a sorrendben: Graphics.

## 2026-12-16 — 0.0.96: Fusion Core — Devices modul (C++), a gép Wi-Fi-gombja
- István: a 0.0.95 rendben; a Wi-Fi fizikai gombja nem reagál → a 7.0-s képből hiányzó laptop-gombmodulok
  (`wireless-hotkey`, `hp-wmi` + más gyártók) az `EXTRA_MODULES`-ben; kikapcsoláskor „Wi-Fi kikapcsolva” értesítés.
- Kész: `desktop/core/cpp/devices.{h,cpp}` (inotify a `/dev/fusion`-ön, a csatolások POLLPRI-jelzése), szerződés +
  leírás, a Shell eszközei / meghajtói a Core jelzéseiből (a 2 mp-es ütem csak a fedél), teszt 9/9, önteszt `devices=ok:…`;
  javítás: üres listás tulajdonság sem marad ki a `GetAll`-ból. `docs/W13-core-devices.md`.
- **Nem próbált:** a Wi-Fi-gomb a ZBookon, valódi lézer / nyomtató / pendrive, QEMU.
- Következő a sorrendben: Storage.

## 2026-12-16 — 0.0.95: Fusion Core — Network modul (C++)
- ZBook-mérés a 0.0.94-gyel: ébresztés 52/52 /perc (előtte 240/299), C++: PSS 3,3 MB, 10 ms CPU / perc, indulás 34 ms.
- Kész: `desktop/core/cpp/network.{h,cpp}` (iwd-jelzések, SignalLevelAgent, rtnetlink), a szerződés és a leírás, a
  D-Bus-szabály (`/usr/share/dbus-1/system.d/fusion-core.conf`), a Shell Wi-Fi-je a Core jelzéseiből (az 5 mp-es
  lekérdezés csak tartalék), `tests/fusion-core-network-test.py` (hamis iwd, 7/7), önteszt `network=ok:…`.
- **Nem próbált:** a valódi iwd a ZBookon (ügynök, jelerősség, bontás / visszakapcsolás), QEMU.
- Következő a sorrendben: Devices (udev; a Shell 2 mp-es eszköz-lekérdezése).

## 2026-12-16 — 0.0.94: Core-döntés (C++), kevesebb ébresztés
- ZBook-mérés (0.0.93, `fusion core bench`): indulás python 244 / cpp 35 ms, PSS 14,7 / 4,5 MB, CPU 50 / 30 ms/perc,
  Refresh 2,0 / 0,8 ms, ébresztés 240 / 299 /perc; akku ki-be: az irányítópult azonnal vált. 0 uevent 30 mp alatt →
  az ébresztést a hőmérők teljes körbeolvasása okozta.
- **István döntései: a Core nyelve C++; a modulok sorrendje: Network → Devices → Storage → Graphics → Process.**
- Kész: a hőmérők listája egyszer, 5 mp: csak a fő hőmérők, 30 mp: mind (mindkét változat); a C++ az alap
  (`fusiond`, `fusion.core`); a `selftest` QML-próbája QtQuickkal. Szerződés-teszt 17/17.
- **Következő:** ZBook-on újramérni az ébresztést (`fusion core bench`); utána a Network modul (iwd-jelzések) C++-ban.

## 2026-12-16 — 0.0.93: Fusion Core (szerződés + Python / C++ fusiond + Fusion.Core QML), magyar billentyűzet a mentőhéjban
- ZBook a 0.0.92-vel: **minden rendben** (István, 13:15) — a 7.0-s kernel, a Wine 12.0-rc2, a 0.0.88–0.0.92 együtt.
- István: „4. és 3. pont mehet”, „Folytathatod, a végén mehet a mainre” (a félkész munka közben a `munka/0.0.93` ágon
  volt mentve, „tarts kis szünetet, ments mindent”).
- Kész: `docs/api/core.md` + `desktop/core/dbus/org.fusionos.Core.xml`; `desktop/core/fusiond.py` (A), `desktop/core/cpp/`
  (B + `Fusion.Core` QML-modul), `build/steps/core.sh` (`build/fusion-build core`, chrootban), D-Bus-aktiválás + systemd
  felhasználói egység, `fusion core …`, `fusion-core-bench`, az irányítópult akku / hőfok a Core-ból (`CoreBridge.qml`),
  `tests/fusion-core-test.py` (17/17), önteszt `FUSION-CORE`; mentőhéj: `initramfs/fusion/hu.bmap` (`loadkmap`).
- Próba: felhőben (szerződés-teszt, selftest, aktiválás, irányítópult Xvfb-ben jelzésre frissülve, chrootos fordítás,
  QEMU-gépelés). **Nem próbált:** ZBook (mérés, valódi uevent, aktiválás a munkamenetben), QEMU-build.
- **Nyitott, István dönt:** a mérés után a Core nyelve; a modullista jóváhagyása (`docs/api/core.md`).
- Ellenőrzés: `docs/W11-fusion-core.md`.

## 2026-12-16 — 0.0.92: a 7.0-s indítási hiba javítva (üres initramfs-modullista)
- A 0.0.91 kiírása a ZBookon: `modulok:` üres, `lemezek: nincs`. Ok: `_resolve_modules` a `pipefail` alatt a 7.0-ban
  beépített `xhci-pci`-nél csendben kilépett (folyamat-behelyettesítésben) → üres lista, nincs `ahci`.
- Javítás: `build/steps/build.sh` (`|| true`, a feloldás külön lépés, hibája / üres lista = `die`). Felhőben a valódi
  `_make_initramfs`-szel + QEMU AHCI: 9 modul, a FUSION_A/B/DATA látszik. **A ZBookon még nem próbált.**
- István: a mentőhéjban az AltGr (pl. `|`) nem megy — ott amerikai a kiosztás (nyitott, ha kéri: magyar kiosztás).

## 2026-12-16 — 0.0.91: hibakeresés a 7.0-s indítási hibához, letöltő-javítás
- ZBook, 0.0.90 (fénykép): „A rendszerkép partíciója nem található (FUSION_B)” a próba-indításnál → a 0.0.88-ra
  esik vissza. A build előtte a 166 MB-os modulcsomagnál `curl: (18)`-cal megszakadt (kézi letöltéssel ment tovább).
- QEMU-ban (7.0 + a mi initramfs-ünk + AHCI) a partíciók látszanak — **a ZBook-hiba oka még ismeretlen.**
- `initramfs/fusion/init`: `diag()` a rescue-ben (be nem töltött modulok + hibaüzenet, modulok, lemezek, partíciók,
  boot-lemez, kernelnapló SATA-sorai), a próba-indításnál Enter → mentőhéj. `build/steps/fetch.sh`: haladás 15 mp-enként,
  `curl --retry-all-errors --speed-limit -C -`.
- **Következő:** a ZBook képernyőjének fényképe a hibakereső kiírással; ha a 7.0 nem javítható, vissza a 6.8-ra
  (build.conf, `docs/W9-kernel-wine-dokk.md` „Visszavonás”).

## 2026-12-16 — 0.0.90: saját színes ikonkészlet, rendszerfigyelő, Hardver-oldal
- A 0.0.88-ban vállalt sorrend két lépése egyben (István: „mehet minden végig, csak a nagyobb munkák után tesztelünk”).
- Ikonok: `tools/make-icons.py` új csempe (színátmenet, fény, szegély, árnyék), mind a 28 `app-*.svg`; a programtár a
  saját ikont csempe nélkül mutatja.
- `fusion.hwinfo` (új: `inventory()`, `Monitor`), `fusion hwinfo [monitor] [--json]`; Feladatkezelő → Teljesítmény
  (`fusion-tasks --teljesitmeny`, Ctrl+Tab), Beállítások → Hardver (`HardwarePage.qml`, `hardwareRefresh`);
  keresőbejegyzések; API-leírás.
- Próba (felhőben): ikon-mintalap, Teljesítmény terhelés alatt, Hardver-oldal, `--selftest` (Feladatkezelő PERF ok,
  Beállítások QML/SLOTS ok), API 88/88, hwprobe 44/44. **Nem próbált:** a ZBook valódi adatai, QEMU.
- **A 0.0.89 és a 0.0.90 együtt tesztelendő a ZBookon** (még nem futott build).
- Ellenőrzés: `docs/W10-ikonok-hardver.md`.

## 2026-12-16 — 0.0.89: kernel 7.0, Wine 12.0-rc2, a dokk automatikusan elbújik
- ZBook 0.0.88: a frissítés rendben (István); panasz: a dokk teljes képernyőnél is helyet foglal → javítva.
- **István döntései:** kernelcsere most (7.0.0-44 HWE), **a 470-es NVIDIA-driver nélkül** (csak Nouveau); Wine 12 RC
  a képbe; sorrend utána: 0.0.90 saját ikonkészlet, 0.0.91 rendszerfigyelő + Hardver-oldal; tesztelés a nagyobb
  lépések után.
- `build.conf`: kernel 7.0.0-44 (nincs modules-extra), `NVIDIA_ENABLE=0`, új HDA-kodeknevek, Wine 12.0-rc2;
  `build/config/kernel-base-modules.list` (új); a modulok a letöltött csomagból (`customize.sh`); a 470-es profil a
  `tests/fixtures/profiles-470/` alá; a 470-es és a KMS-nélküli boot-bejegyzés törlődik (`fusion-update`
  `RETIRED_ENTRIES`; javítva a minden indításkor újra létrehozott „Fuzio - NVIDIA 470 tartalek” UEFI-bejegyzés).
- Dokk: `dock = auto|fixed` (`fusion.style`, `fusion-style set dock`, Beállítások → Asztal), „auto”-ban nem foglal,
  elbújik, ha ablak lóg rá, az egér a képernyő alján előhozza.
- Próba (felhőben): modulmásolás a 7.0-s csomagon (1054 modul, 40 MB), a Wine-foltok illeszkednek, dokk Xvfb-ben;
  hwprobe 44/44, API 79/79, Beállítások önteszt. **Nem próbált:** a teljes build, a Wine 12 fordítása, a ZBook a
  7.0-val (Nouveau/NVK, órajel, altatás, hang, Wi-Fi, BT, soros portok, LightBurn), QEMU.
- Ellenőrzés: `docs/W9-kernel-wine-dokk.md`.

## 2026-12-16 — 0.0.88: arculat István látványterve szerint
- **István döntései:** a látványterve az irány (0.0.88 arculat, 0.0.89 saját színes ikonkészlet, 0.0.90 rendszerfigyelő
  + Hardver-oldal); alap kiemelőszín az ibolya (`#8b7cf6`). Az architekturális auditot (Claude Doc, 0.0.87) elfogadta.
- Háttérkép (`desktop/wallpapers/`, `tools/make-wallpapers.py`), áttetsző Shell-panelek (csak futó picommal;
  `glx`-nél `dual_kawase` elmosás), nagyobb dokk (`DOCK_HEIGHT = 78`), programtár oldalsávval, négy asztal 2×2
  (JWM + áttekintő), kör alakú mérők; Beállítások → Asztal → Megjelenés: háttérkép, elmosás; `fusion-style set
  wallpaper|blur`. Javítás: az áttetsző QQuickView mélységpuffert kap (különben a képek eltűntek).
- Próba (felhőben, Xvfb + JWM + picom xrender): képernyőképek, 4 asztal, háttérkép-csere, `jwm -p`, Beállítások
  önteszt, hwprobe 43/43, API 79/79. **Nem próbált:** ZBook (elmosás glx-szel Nouveau-n, sebesség; 470), QEMU-build.
- Ellenőrzés: `docs/W8-arculat.md`.

## 2026-12-15 — 0.0.87: COSMIC-szerű asztal X11-en
- ZBook 0.0.86: Nouveau, `0a` a bootkor és ébredés után, csak NVK, NumLock — mind rendben (István). Egyhetes próbaüzem fut.
- **István döntései:** a COSMIC (csak Wayland) nem jön, az X11 + JWM marad, de „mintha COSMIC lenne”; elemek: megjelenés,
  felső sáv + alsó dokk, indító + programtár, munkaterület-áttekintő (automatikus csempézés: nem).
- Shell: `TopBar.qml` (az ablak neve „Fusion Panel” maradt), `Dock.qml` + `DockMenu.qml` (`~/.config/fusion/dock.json`),
  `Launcher.qml` (a `StartMenu.qml` helyett), `Library.qml` (Super+A), `Overview.qml` (Super+W, asztalképek, áthúzás),
  `PowerPopup.qml`; `fusion-shell library|overview` (SIGRTMIN+1/+2); a `Panel.qml` és a `StartMenu.qml` törölve.
- Megjelenés: `fusion.style` + `fusion-style` (kiemelőszín, sarkok, kompozitor), picom (`session.compositor` a profilokban:
  glx / xrender / off), JWM `<Include>$HOME/.cache/fusion/style/jwm-style.xml`, `Theme.qml` a `fusionStyle`-ból;
  Beállítások → Asztal → Megjelenés. A `fusion-gpu-clock` naplójavítása is itt.
- Próba (felhőben, Xvfb + JWM + picom xrender): minden új ablak, Super→Super+A váltás, ablak áthúzása az áttekintőben,
  dokk-csoportosítás, kiemelőszín; `hwprobe-test.sh` 43/43, `fusion-api-test.py` 79/79, Beállítások önteszt.
  **Nem próbált:** ZBook (picom glx Nouveau-n: sebesség, LightBurn, SolidCraft, videó), valódi Super-billentyű, QEMU.
- Ellenőrzés: `docs/W7-cosmic-asztal.md`.

## 2026-12-15 — 0.0.86: a Nouveau az alap NVIDIA-driver, a 470 tartalék; NumLock
- `0f` mérés (0.0.85): az órajel beállt, a glmark2 vége felé az X leállt (kernel GPU-hibát nem jelzett) → a `0f`
  nem stabil. **István döntése:** Nouveau `0a` az alap (próbaüzem, ~1 hét), a 470 tartalék.
- Nouveau-profil: `priority = 9` (a 470 elé, minden NVIDIA kártyára), `session.vk_icd = nouveau_icd.json`,
  `gpu.pstate = below-top`; `fusion-gpu-clock` + `fusion-gpu-clock.service` (boot) és a `system-sleep/fusion`
  (ébredés) állítja; `fusion-admin gpu pstate set below-top`; parancssor: `fusion.gpu.pstate=off|<szint>`.
  Indítómenü: „Fúzió — tartalék: NVIDIA 470 (zárt driver)” (`fusion-nvidia-470`).
- NumLock (István kérése): `numlockx` a képben, az xinitrc bekapcsolja; Beállítások → Eszközök → Billentyűzet
  (`numlockRefresh`/`numlockSet`, `~/.config/fusion/numlock`), ikon: `desktop/icons/keyboard.svg`.
- Próba (felhőben): `hwprobe-test.sh` 43/43 (a 470-es tesztek a parancssori felülírással), `fusion-api-test.py`
  79/79, a `fusion-gpu-clock` 5 esetre hamis fán, a Beállítások öntesztje (QML ok, SLOTS ok, NumLock mentés).
  **Nem próbált:** a NumLock tényleges bekapcsolása (Xvfb nem kezeli), QEMU (`FUSION-M2: NUMLOCK on`), ZBook.
- Nyitott: egyhetes próbaüzem, utána végleges döntés; a SolidCraft-henger hibája a 470-en (Nouveau alatt nincs).

## 2026-12-15 — 0.0.85: a 0.0.84 mérései; a legfelső Nouveau-órajel megerősítéssel
- ZBookos mérés (0.0.84): 470 → glmark2 1727, vkmark 1718, 62 °C; Nouveau `07` → 492 / 245; Nouveau `0a` → 1037 / 442,
  63 °C. LightBurn, Firefox (4K is), ablakok, altatás mindhárom úton rendben. **A SolidCraft hengerpalástja csak a
  470-nel esik szét**, Nouveau alatt hibátlan (a korábbi „ronda henger” hibák valószínűleg a 470-hez kötődnek).
  Akku-mérés: István szerint nem releváns.
- A `0f` (2800 MHz memória) a 470 saját memóriasebessége; a kockázat a GDDR5 átállítása (fagyás), nem a hő. Ezért
  `fusion-admin gpu pstate set 0f lefagyhat` (előtte `sync`), `fusion-gpumeasure --pstate 0f --risky`.
  A mérő „Ablakok” kérdése egyértelmű lett (az eddigi „n” = rendben).
- Próba (felhőben): hamis debugfs-fán a megerősítés nélküli / rossz szavas elutasítás, a `0f lefagyhat` beírás;
  `hwprobe-test.sh` 40/40. **Nem próbált:** ZBook, build.
- Nyitott: a `0f` mérése → döntés (István lehetőségei: marad a 470 / Nouveau az alap `0a`-val vagy `0f`-fel, a 470
  tartalék).

## 2026-12-15 — 0.0.84: GPU-mérés — Nouveau + NVK a 470 mellett
- István kérése: vizsgáljuk meg a 470 leváltását Nouveau + NVK-ra. Döntés: **most nincs csere**, előbb mérés
  (elemzés: a projekt `Alaprendszer-vizsgalat.md` 7. fejezete). Alapból a 470 indul, a Nouveau a „mérés: Nouveau”
  indítási bejegyzéssel.
- Képbe: `mesa-vulkan-drivers` (asahi/gfxstream nélkül, `build/steps/rootfs.sh`), `glmark2-x11`, `vkmark`.
  Nouveau-profil: `vulkan.max = mesa`; 470-es profil: `session.vk_icd = nvidia_icd.json` → az `xinitrc` beállítja a
  `VK_DRIVER_FILES`/`VK_ICD_FILENAMES` és `NODEVICE_SELECT=1` értékét (a 470-es munkamenet csak az NVIDIA ICD-t látja).
- `fusion-admin gpu pstate list | set <szint>|auto` (csak Nouveau mellett, debugfs; a legfelső szint tiltva).
  `fusion-gpumeasure` (glmark2, vkmark, hőfok, `--battery`, kézi kérdések → `/data/fusion/gpumeasure-…txt`).
  Önteszt: `FUSION-GPU: CHECK`, `FUSION-GPU: PSTATE-GUARD 1`. Leírás: `docs/W6-gpu-meres.md`.
- Próba (felhőben): `hwprobe-test.sh` 40/40, `fusion-api-test.py` 79/79; a mérőprogram Xvfb-n, szoftveres grafikán
  végigfutott; az xinitrc ICD-része 5 esetre; a `gpu pstate` hamis debugfs-fán. **Nem próbált:** build, QEMU-teszt,
  a ZBookon semmi (NVK a K1100M-en, valódi pstate, 470-es ICD-rögzítés, képméret).
- Nyitott: István mérései (470; Nouveau; Nouveau `--pstate 0a`; akku 30 perc) → döntés a driverről.

## 2026-12-06 — 0.0.83: mentés törlése
- István kérése: a régi (2026-10-31, kézi, 21,2 GB) mentést törölni a Tárhelyről — eddig nem lehetett (root fájl,
  az automatikus ritkítás csak az automatikus mentésekhez nyúl).
- `fusion-backup delete <mentés>` (csak a csatolt kötetek listázott, teljes mentése; az egyetlen nem törölhető),
  `fusion-admin backup delete` (útvonal: `$MEDIA/<kötet>/FusionOS-mentes/fusion-data-…`), Beállítások: `backupDelete`
  slot, `BackupPage.qml`: „Törlés…” → „Biztosan törlöd?” / Mégse. Önteszt: `FUSION-T3: DELETE-GUARD only=1 outside=1`.
- Próba (felhőben): ideiglenes tmpfs-köteten két mentéssel a törlés, az egyetlen védelme, nem létező útvonal; az
  admin útvonal-szűrője (`..`, mappán kívül); a Beállítások öntesztje (QML, slotok). **Nem próbált:** rendszerkép,
  QEMU-teszt, a ZBookon a törlés.

## 2026-12-03 — 0.0.82: zram + earlyoom; DOS-játékok (fusion-dos)
- Ok: a SolidCraft fordítása a ZBookon (15 GB, swap nélkül) OOM-ölést, majd lefagyást okozott (a SolidCraft
  `fuzio-build.sh` javítva: `abb409c169`, `df6a59386e` — 2 párhuzamos feladat). István kérte a zramot a Fúzióba.
- Memória: `systemd-zram-generator` (a memória fele, zstd, prio 100: `rootfs/overlay/etc/systemd/zram-generator.conf`),
  `vm.swappiness=180`, `vm.page-cluster=0` (`etc/sysctl.d/60-fusion-zram.conf`), a `zram` az `EXTRA_MODULES`-ban
  (a 6.8.0-142-ben a `zram.ko` a linux-modules-extra-ban van), `earlyoom` (`etc/default/earlyoom`: előbb a fordítók,
  soha az asztal). Döntés: nem `systemd-oomd`, mert az egész asztali munkamenetet (`session-1.scope`) állítaná le.
  Önteszt: `FUSION-MEM`.
- DOS-játékok (István kérése): `desktop/games/dos/` (`fusion_dos.py`, `qml/Dos.qml`), Norton Commander-szerű,
  DOSBox 0.74-3 (`dosbox` a packages.list-ben), játékok: `~/DOS-játékok`; leírás: `docs/W2-dos-jatekok.md`.
  Start menü (`apps.json`: `dos`), `customize.sh` (chmod, `/usr/bin/fusion-dos`), önteszt `FUSION-DOS`,
  `build/steps/test.sh` (APPS-lista: `vaskrom,dos,terminal`; DOS, MEM ellenőrzés).
- Próba (felhőben, Ubuntu 24.04): `fusion-dos --selftest` ok (valódi DOSBox-futás ablak nélkül), képernyőkép,
  billentyűs telepítés; az earlyoom paraméterei `--dryrun`-nal, a zram-generator a beállításból egységet készít;
  `sh -n`/`bash -n`. **Nem próbált:** a rendszerkép építése, a QEMU-teszt, a ZBookon semmi (zram, earlyoom, valódi
  DOS-játék grafikával/hanggal/egérrel, teljes képernyő NVIDIA 470-nel).
- Nyitva: új telepítő pendrive a 0.0.82 `.fupd`-ből (Rendszerfrissítés → Telepítő pendrive készítése…); Wine 12.0
  januárban (a 11.23-ra a két javítás ráillik, de István várni akar).

## 2026-11-26 — 0.0.81: Windows-programok WebView2-je; ElegooSlicer (Windows) kamerával
- István commitolta a ZBookon (`165295e`): az fwr minden programnak Windows 7-et jelent a `msedgewebview2.exe`-re
  (`Wine\AppDefaults`) — Windows 10-ként a WebView2 GPU-folyamata újra és újra összeomlott, a felület üres maradt;
  az `fwr install` a profil környezeti változóival fut; recept: `fwr/profiles/elegooslicer-windows.fwr`.
- Kipróbálva (István): a Windowsos ElegooSlicer a Fúzióban fut, a CC2 kameraképe látszik.
- Miért nem a Linuxos: az AppImage-ben csak az Agora üzenetküldő könyvtára van (`libagora_rtm_sdk.so`), a videós nincs,
  így felhőn át nincs kép; a nyomtató helyi kamerája (`http://<IP>:8080/?action=stream`, MJPEG) a gyári firmware-en
  (02.01.01.13) nem válaszolt — ki-be kapcsolás után sem (ismert hiba, a Neme77 közösségi firmware javítja).
- Nyitva: a Linuxos ElegooSlicer maradjon-e a gépen (István 2026-11-25-én mindenestül törölni akarta, utána újra fent volt).

## 2026-11-24 — 0.0.80: a 3D nyomtató kikapcsolható; avrdude a képben
- István döntése: a Klipper mostanában nem kell (a 4MAX lapjára egy saját ágyfűtés-vezérlő firmware kerül,
  `agyfutes_4max`, PlatformIO/Arduino); a Klipper-csomag maga nem módosul, csak kikapcsolható.
- Fájlok: `printer/systemd/fusion-klipper.service`, `fusion-moonraker.service` (`ConditionPathExists=!/data/printer/disabled`),
  új `rootfs/overlay/etc/systemd/system/nginx.service.d/fusion-printer.conf` (ugyanez), `fusion-admin printer status|on|off`,
  Beállítások → Nyomtató (Klipper): Kikapcsolás / Bekapcsolás (`printerEnable` slot, `devices.py`, `PrinterPage.qml`),
  az Asztal nyomtató-kártyája kikapcsolva rejtve (`dashboard.py`, `Desktop.qml`), az önteszt M5 része kihagyva
  (`FUSION-M5: DISABLED`), `avrdude` a `rootfs/packages.list`-ben, `VERSION`, `README.md`, `CLAUDE.md`.
- Próba: `sh -n` a fusion-admin-ra és az önteszre; `fusion-settings --selftest` (QML ok, SLOTS ok); a két QML lefordul.
  **Nem próbált:** a rendszerkép építése, a kikapcsolás valódi systemd alatt, a Shell önteszte (itt nincs X), az avrdude
  a ZBookon.
- Az ágyfűtés-firmware feltöltése a ZBookon (Klipper kikapcsolva): mentés `avrdude … -U flash:r:klipper_backup.hex:i`,
  feltöltés `-U flash:w:agyfutes_4max.hex:i`, soros terminál: `/usr/lib/fusion/printer/klippy-env/bin/python -m serial.tools.miniterm /dev/ttyUSB0 115200`.
  Vissza: a mentés visszaírása, majd Bekapcsolás.

## 2026-11-21 — 0.0.79: az ElegooSlicer AppImage indul (libGLU, WebKit-rajzoló)
- István kérése: a hétfőn érkező Elegoo Centauri Carbon 2-höz az ElegooSlicer (GitHub, elegooofficial, v1.5.3.5 AppImage).
- A ZBookon a Programkezelő telepítette, de nem indult: `libGLU.so.1` hiányzott (kód 127); a `libGLU` és a `libmspack`
  kézi pótlása után elindult, de a beállító varázsló (WebKitGTK) üres volt: `DRM_IOCTL_MODE_CREATE_DUMB … Permission
  denied`, `Failed to create GBM buffer` (a 470-es NVIDIA). `WEBKIT_DISABLE_DMABUF_RENDERER=1`-gyel jó (István próbálta).
- Fájlok: `rootfs/packages.list` (`libglu1-mesa`, `libmspack0t64`), `rootfs/overlay/usr/lib/fusion/session/xinitrc`
  (`WEBKIT_DISABLE_DMABUF_RENDERER=1` a munkamenetben, felülírható), `VERSION`, `README.md`.
- Próba: a két csomag megvan a noble main-ben (apt-cache); `sh -n` az xinitrc-re. **Nem próbált:** a rendszerkép
  építése, a 0.0.79 a ZBookon. Átmenetileg a ZBookon a két könyvtár az ElegooSlicer `bin/` mappájában, és az `AppRun`-ba
  kézzel beírva a WEBKIT-sor — egy újratelepítés ezt eltünteti, a 0.0.79-cel már nem kell.
- Nyitva: a nyomtató hozzáadása és egy próbanyomtatás a CC2-vel (hétfőtől).

## 2026-11-18 — 0.0.78: Frissítés a forrásból a Programkezelőben
- István kérése: a két játék (és a SolidCraft) frissüljön a Programkezelőből, mint a többi program.
- Fájlok: `programs/fusion_programs.py` (`install_native` / `install` `origin`, `update_from_source`, `source_status`,
  `info`: `canUpdate`, `buildDir`), `programs/fusion-programs` (`--from-source`, `--build`, `--version`, `source`),
  `desktop/settings/qml/ProgramsPage.qml` („Frissítés a forrásból”, „forrásból: …”), `rootfs/overlay/usr/lib/fusion/bin/fusion-selftest`
  (SOURCE), `docs/W2-forrasbol-frissites.md`, `VERSION`, `README.md`. A projektekben: SolidCraft és Ördögös
  `scripts/fuzio-build.sh`, Vas & Króm `tools/fusion-install.sh` (`--build`) — csak az új Programkezelőnek adják át a forrást.
- Próba (felhőben): hamis projekttel végig (telepítés, 1 új commit, frissítés → kész (1.1), commitolatlan → nem frissít);
  a szkriptek hamis régi/új Programkezelővel; `fusion-settings --selftest` QML/SLOTS ok. **Nem próbált:** a ZBookon
  (build, a valódi fordítás a gombról, a Fejlesztődoboz a Programkezelőből indítva).
- A 0.0.78 szám korábban a visszavont távoli elérésé volt (nem épült, nem futott); most ez kapja.

## 2026-11-13 — a 0.0.78 (Távoli elérés: Tailscale, SSH, VNC) visszavonva
- István döntése: túl körülményes (külön app a telefonon, kulcs), „vegyük ki az egészet”. A 0.0.78 commitja
  (`50db831`) visszavonva (`git revert`); a változat marad 0.0.77. Nem volt buildelve, a ZBookon nem futott.
- Ha később újra szóba kerül: a régi megoldás a `50db831` commitban van (`docs/W6-tavoli-eleres.md`).

## 2026-11-07 — 0.0.77: 7z kicsomagolás; FusionAI: Pull a saját távoli ágról, Fordítás és telepítés
- István kérése: a .7z kicsomagolása a Fájlkezelőben, plusz a megbeszélt teendő (2026-11-06): a FusionAI Pull a
  SolidCraft `fuzio` ágán is húzzon, és egy gomb fordítsa le és telepítse a SolidCraftot.
- Fájlok: `rootfs/packages.list` (`7zip`); `desktop/files/fusion_files_backend.py` (`sevenzip`, `is_7z`,
  `sevenzip_entries`, `FileOps._extract_7z`, `_place`), `desktop/files/fusion_files.py` (önteszt), `desktop/files/qml/Files.qml`
  (a .7z a kicsomagolható listán); `desktop/ai/fusion_ai_core.py` (`pull`: azonos nevű távoli ág; `build` / `install`
  beállítás, `scripts/fuzio-build.sh` felismerése), `desktop/ai/fusion_ai_app.py` (`buildProject`, `installBuilt`,
  `buildReady`, önteszt), `desktop/ai/qml/AI.qml` (gomb, két beállítás-mező, „Telepítsem?” ablak); `docs/W2-7z-kicsomagolas.md`,
  `docs/W3-fusionai.md` 6c; `VERSION`, `README.md`; a `CLAUDE.md`-ből törölve a teendő. A SolidCraft repóban
  (`fuzio` ág): `scripts/fuzio-build.sh` `--no-install` és `--install` módja.
- Próba (felhőben, forrásból): `fusion-files --selftest` → RESULT ok (7Z, 7ZLIST, 7ZSKIP); jelszavas 7z → hibaüzenet;
  `fusion-ai --selftest` → RESULT ok (PULL-OWN-BRANCH, PULL-BRANCH, BUILD, INSTALL, BUILD-FAIL, UI); a SolidCraft
  szkript módjai helyettesítő parancsokkal.
  **Nem próbált:** a build és a telepített 0.0.77 a ZBookon; a valódi SolidCraft-fordítás a gombról (30–60 perc) és
  a telepítés; ha a Fejlesztődoboz épp nyitva van egy terminálban, a `fusion-dev box run` (egyszerre egy példány).
- Döntés (Claude): a RAR nem került be (a `7zip-rar` multiverse, nem szabad licenc); jelszót a Fájlkezelő nem kér.

## 2026-11-05 — 0.0.76: FusionAI — Pull gomb, csak olvasó parancsok kérdés nélkül, kiférő jóváhagyó ablak
- István kérése (FusionAI-ban, helyben): az 1–3. pont a „mit módosítanál magadon” listából, kiegészítésekkel.
  (a) A gitből csak a status/log/diff/show/for-each-ref menjen kérdés nélkül, `-c`, `--output`, `-o`, `--ext-diff`
  kapcsolóval ezek is kérdezzenek. (b) A projekten belüli `.dev.vars`, `.env*`, `*.pem`, `*.key`: a Read és a Bash
  is deny. (c) Csőnél minden tag engedélyezett legyen; `&&`, `;`, `>`, `$( )`, fordított aposztróf, `find -exec`
  jóváhagyós marad. (d) Az önteszt próbálja végig a trükköket.
  Menet közben: a jóváhagyó ablak kétszer kilógott a képernyőből (hosszú próbaparancs, a gombok nem látszottak) →
  javítás ugyanebben a változatban. István utasítása: a próbák a `desktop/ai/tests/` alá, fájlba kerüljenek, és rövid
  paranccsal fussanak, ne hosszú, beágyazott Bash-sal.
- Fájlok: `desktop/ai/fusion_ai_core.py` (`pull`, `_safe_readonly`, `_pipeline`, `_safe_glob`, titkos nevek,
  `is_fusion_repo`, új `system_prompt`, `autoPull` beállítás); `desktop/ai/fusion_ai_app.py` (`pullProject`,
  magától projektnyitáskor / új munkamenetnél, megjegyzés Claude-nak, `saveSettings(…, autoPull)`, önteszt);
  `desktop/ai/qml/AI.qml` (Pull gomb, beállítás-kapcsoló, a jóváhagyó ablak korlátai); új: `desktop/ai/tests/classify_cases.py`
  (106 eset, önállóan is fut), `desktop/ai/tests/ui_check.py` (offscreen ablakmérés); `docs/W3-fusionai.md` 6b.;
  `VERSION`, `README.md`; a `CLAUDE.md`-ből törölve a „git pull gombnyomásra” teendő.
- Próba (ZBook, forrásból, próba-Claude-dal): `python3 desktop/ai/fusion_ai_app.py --selftest` → 167 ellenőrzés, mind
  ok (RESULT ok). Ebből PULL ×7 (bare remote + második klón), PROMPT, 106 CLASSIFY, UI: 1180×760 és 860×520 ablaknál
  a jóváhagyó ablak kifér, az összefoglaló 3 sor.
  **Nem próbált:** a build és a telepített 0.0.76; a Pull gomb a valódi GitHub-repón; a valódi Claude Code-dal a
  kérdés nélküli olvasó parancsok és az ablak. Ismert korlát: a teljes projektre futó Grep a titkos fájlok tartalmát
  nem zárja ki (részletek: `docs/W3-fusionai.md` 6b.).
- Visszavonás: a fenti fájlok visszaállítása a 0.0.75-ös commitra (`779842e`); a beállításban az `autoPull` kulcs
  magától figyelmen kívül marad.
## 2026-11-05 — 0.0.75: kijelző ki gombbal és tétlenség után, videó alatt nem
- István: nem találta, hol a fedél-beállítás → Beállítások → Rendszer → ENERGIA (most a Start menü keresője is
  megtalálja: „fedél”, „kijelző”, „energia”). Kérés: kijelző ki gombbal, időzítő x perc tétlenség után, videó alatt ne.
- Új: `desktop/lib/fusion/screen.py` (Fúzió API), `desktop/shell/screensaver.py` (`org.freedesktop.ScreenSaver`
  Inhibit/UnInhibit a Shellben; a kérő kilépésekor magától megszűnik); `fusion_shell.py`: `tick_screen` (5 mp),
  `screenOff`, a fedél felnyitásakor a beállítás áll vissza (eddig `-dpms`); Start menü → kikapcsolás → „Kijelző ki”;
  jwmrc: Ctrl+Alt+K és XF86ScreenSaver → `fusion-shell screen-off`; Beállítások → Rendszer → Energia: „Kijelző ki
  tétlenség után” (Soha/5/10/15/30/60 perc, a `~/.config/fusion/screen-off` fájlban, root nélkül), „Kijelző ki”,
  „Most ébren tartja: …”. Alapérték: Soha. Leírás: `docs/W2-kijelzo-ki.md`.
- Próba (fejlesztőgépen): utánzott `xset` + valódi D-Bus-munkamenet — Inhibit → `-dpms`, UnInhibit / a kérő kilépése →
  vissza az időzítő, kikapcsolt kijelzőhöz nem nyúl, „Soha” → `-dpms`, a `/ScreenSaver` út gdbus-szal (uint) is jó;
  `fusion-settings --selftest`: SCREEN logic=ok, QML ok, SLOTS ok; a StartMenu.qml betölt; jwmrc XML jó.
  ZBookon: István, 2026-11-05 17:31 — „Jó lett” (telepítve és kipróbálva).
- Teendő a FusionAI-nak: a GitHub-repó új címe `https://github.com/dobosistvanhun-art/Fuzio.git` (a régi átirányít);
  ha a ZBookon még a régi az `origin`: `git remote set-url origin https://github.com/dobosistvanhun-art/Fuzio.git`.
## 2026-11-04 — 0.0.74: a Firefox „Megnyitás mappában” a Fájlkezelőt nyitja
- István (képernyőkép): a Firefox Letöltések ablakában a mappa ikonra „Open With… / No Apps available” jön. Ok: a
  képben nem volt `.desktop`-bejegyzés `inode/directory`-ra, így a portál (xdg-desktop-portal-gtk) nem talált mappakezelőt.
- Javítás: `desktop/files/fusion-files.desktop` (`Exec=fusion-files %U`, `MimeType=inode/directory`, `NoDisplay`), a
  `rootfs/customize.sh` a `/usr/share/applications/`-ba teszi, és `mimeapps.list`-ben alapértelmezettnek jelöli;
  `fusion_files.py`: `start_path()` — `file://` cím, fájl → a mappája, idegen cím / nem létező → saját mappa.
- Próba: a `start_path` 8 esete (ékezetes, szóközös, `localhost`, idegen gép, https, nem létező) jó, a
  `customize.sh` szintaxisa jó. **Nem próbált:** a teljes `fusion-files --selftest` (itt nincs PyQt6), a build és a
  Firefox-gomb a ZBookon — a 0.0.74 telepítése után kell megnézni (Firefox → Letöltések → mappa ikon).
- Visszavonás: a két új sor a `customize.sh`-ban és a `.desktop` fájl törlése.
## 2026-11-01 — ötlet későbbre (István: „ne most, majd ha lesz vele dolgunk”)
- FusionAI: munkamenet indításakor (vagy egy gombbal) magától `git pull --ff-only` a kiválasztott projekten, hogy a
  webes Claude-dal készült változások (`CLAUDE.md`, `docs/ATADAS.md`) kézi parancs nélkül meglegyenek. Nem
  commitolt munka / eltérő ág esetén ne húzzon, csak szóljon.
## 2026-11-01 — webes Claude: 0.0.73, lassú Google Drive a Fájlkezelőben
- István: „a Google a fájlkezelőben iszonyat lassú”. Ok (a forrásból): a `fusion-drive.service` `--dir-cache-time 30s`-e
  miatt 30 mp után minden mappa megnyitása újra a Google API-hoz fordult, és a Fájlkezelő `load()`-ja ezt a felület
  szálán várta ki (megakadt). Mérés a ZBookon nem volt; a `~/.local/share/fusion/files.log` „lassú (… mp)” sorai mutatják.
- Javítás: `--dir-cache-time 1000h` (a `--poll-interval 30s` a Drive változásfolyamával érvényteleníti — rclone ajánlás);
  `desktop/files/fusion_files_backend.py`: felhő-/hálózati kötetnél 0,25 mp után háttérben fejeződik be a listázás.
- Próba (fejlesztőgépen, lassított próba-kötettel): gyors mappa szinkron; lassú mappa 0,25 mp-en belül vált, a lista
  megérkezik, a kijelölés a korábbi mappán; továbblépéskor a késő lista eldobva; hiba a háttérben kijelezve;
  `fusion-files --selftest` ok. ZBookon (valódi Drive): István, 2026-11-01 — „jobb lett”.
## 2026-10-31 — webes Claude: 0.0.72, helytakarítás a DATA-n
- István kérdése: mi foglalja a DATA-t (38 GB / 109 GB). Mérés: 34 GB a saját mappa; ebből `fusionos-regi/build`
  8,4 GB (a 0.0.55 buildje — törölve), `solidcraft/target` 4,3 GB (törölhető, `rm -rf`; a dobozban a `cargo` nincs a
  PATH-on), `build/out/release` régi `fusionos.img` + `fusionos-telepito.img` (0.0.69-es `all`, kb. 3,3 GB valódi
  foglalás — törlendő), Flatpak 4,7 GB (nincs nem használt futtatókörnyezet).
- 0.0.72: a `fusion-dev rebuild` takarítása a régi `.img`-ket is törli (próba: ritka 12 GB-os és valódi kép törölve,
  a .fupd marad). ZBookon ellenőrizetlen.
- István döntése: a mentésből **nem** hagyjuk ki a build-mappákat (a javasolt kizárás elvetve).
## 2026-10-31 — webes Claude: 0.0.71, rendrakás: a Beállítások háttere részekre bontva
- `desktop/settings/fusion_settings_parts/`: base (közös segédek, SettingsBase, feladat-protokoll), net, display,
  devices, programs, update, backup, system; a `fusion_settings_backend.py` csak összerakja (mixinek) és a régi
  neveken továbbadja a függvényeket. Kód nem változott, csak áthelyeződött (gépi szétválasztás, sorról sorra ellenőrizve).
- Ellenőrizve (fejlesztőgépen, PyQt 6.11 és a noble-é, a **6.6.1** alatt is): a 114 slot neve és típusa egyezik a
  szétszedés előttivel; pyflakes tiszta; `fusion-settings --selftest`: QML ok, SLOTS ok; a Mentés oldal képernyőképe;
  a .fupd-keresés próbája; a `customize.sh` modul- és QML-ellenőrzése (egy szándékosan hibás QML-lel is: elkapja).
- Új őr: a Beállítások QML-je csak létező slotot hívhat (selftest `SLOTS`, build: `customize.sh`).
- Döntés (webes Claude javaslata): a „közös függvények a Fúzió API-ba” lépés most elmarad — a keresés szerint alig van
  valódi ismétlődés (a /proc/meminfo olvasása 3 helyen, néhány sor); a frissítés/mentés lekérdezései akkor kerülnek
  a `fusion` csomagba, ha egy második program (pl. a Shell) is használná őket.
- ZBookon ellenőrizetlen: a 0.0.71 build és a Beállítások minden oldalának kattintgatása.
## 2026-10-31 — webes Claude: 0.0.70, automatikus heti DATA-mentés a Tárhelyre
- Kész: `fusion-backup auto | auto-get | auto-set`, `fusion-backup-auto.service/.timer` (naponta 12:30 körül +
  indításkor 20 perc múlva; csak töltőn; altatás-tiltással), `fusion-admin backup auto-get|auto-set|auto-now`,
  Beállítások → Mentés: „AUTOMATIKUS MENTÉS A TÁRHELYRE” szakasz. Leírás: `docs/W5-automatikus-mentes.md`.
- Kipróbálva (fejlesztőgépen): a mentés-logika tmpfs-en (7 napon belül kihagy, `--most` ment, a régiekből `keep` marad,
  hiányzó Tárhely → érthető hiba); a Beállítások oldal képernyőképpel (bekapcsolva / Tárhely nélkül); `--selftest` QML ok.
- **ZBookon ellenőrizetlen:** a timer valódi futása, az értesítés, a valódi Tárhely-csatolás, az altatás-tiltás.
- Ugyanekkor a motoros projektben: 1.30.0 (éjszakai D1 → R2 mentés) — commitolva, **nincs élesítve** (ott: `docs/MENTES.md`).
## 2026-10-31 — állapot (István)
- 0.0.67–0.0.69 a ZBookon működik (a .fupd-keresés gyors, az „Új változat a forrásból” gomb végigment).
- Az altatás / ébredés hibája (2026-10-20) **megoldva, működik** — nem nyitott.
- Javasolt sorrend a folytatáshoz (webes Claude): 1. motoros: tesztkészlet + staging; 2. automatikus mentés (Fúzió
  DATA → Tárhely, motoros D1 → R2); 3. rendrakás (Beállítások háttere szétszedve, közös függvények a Fúzió API-ba).
## 2026-10-30 — webes Claude: 0.0.69, új változat a forrásból egy gombbal; VirtualBox ki
- István döntései: a gomb a Rendszerfrissítés oldalon legyen; a build végén kérdezze meg a telepítést; a VirtualBox-os
  rész (vdi, vm) végleg törölve; a teljes lemezkép-készlet csak mérföldkő-kiadáshoz.
- Kész: `fusion-dev rebuild`, a Beállítások gombja és ablakai, a FusionAI `--kimenet` (build-napló elemzése),
  `build/steps/vm.sh` törölve, `all` VDI nélkül — leírás: `docs/W4-forrasbol-frissites.md`.
- Nyitott: ZBook-próba (a Beállítások a forrásból: `python3 ~/Projektek/fusionos/desktop/settings/fusion_settings.py update`).
## 2026-10-30 — webes Claude: 0.0.68, modell a FusionAI-ban
- István döntése: a FusionAI Opus 5.5-tel, medium erőfeszítéssel dolgozzon. Alapból így indul (`--model claude-opus-5-5
  --effort medium`); a fejlécben választható (a `~/.config/fusion/ai.json` őrzi). Önteszt: MODEL-ARGS ok.
## 2026-10-30 — webes Claude: 0.0.67, a lassú .fupd-keresés oka és javítása
- Mérés a ZBookon (`fupd-gyorsmeres.sh`, hidegen indítva): `glob ~/*/build/out/release` **60 mp fölött** (időtúllépés),
  `~/*/*/build…` 7 mp, ugyanez Google Drive nélkül 0,08 mp, a teljes keresés melegen 0,5 mp. Ok: a build-kimenet keresése
  (`update_roots`, 0.0.48 óta) időkorlát nélkül belépett a `~/GoogleDrive` rclone-csatolásba; hideg gyorsítótárnál ez
  percekig várt. A 0.0.54-es javítás csak a bejárást korlátozta, ezt nem.
- Javítás: a saját mappa almappáit `scandir`-ral nézi (d_type, stat és symlink-követés nélkül), kihagyja a
  GoogleDrive / Tárhely / rejtett mappákat és minden csatolási pontot (`/proc/self/mounts`); a bejárás is a mount-listát
  használja `ismount` (stat) helyett. Próba (fejlesztőgép): a régi kód belép a „Drive”-ba, az új nem; a talált .fupd-k
  ugyanazok.
- Nyitott: ZBook-próba (a Beállítások a forrásból vagy a 0.0.67 buildje után); a FusionAI 16:43-kor indított mérése
  elakadt (valószínűleg ugyanezen) — leállítva.
## 2026-10-29 19:10 — holnapi feladat (István)
- **Hiba:** a Beállítások → Rendszerfrissítés még mindig percekig keresi a frissítőfájlt (`.fupd`). Meg kell nézni,
  mit vizsgál végig (mappák, pendrive-ok, Google Drive, build-kimenet), és miért lassú; mérés előtt nem javítunk.
- A nap eredménye: a FusionAI a ZBookon minden próbán átment (0.0.65); a motoros projekt privát GitHub-repóban,
  1.29.1 (szuperadmin-rate-limit) a FusionAI-val elkészítve és élesítve.
## 2026-10-29 18:20 — a FusionAI minden tervezett próbán átment (ZBook) + 0.0.65
- ZBookon igazolva (István): jóváhagyás, tiltás, kiemelt jóváhagyás (commit), Commit/Push gomb, Visszavonás (Bash-sel
  írt sor is, 0.0.64), munkamenet folytatása újraindítás után, átadás új munkamenetbe a naplóból.
- Észrevétel: a folytatott munkamenetben a Claude nem tudta, hogy a módosítását közben visszavontad („nincs
  commitolva, a változás helyben van meg”). 0.0.65: Visszavonás után a következő kéréshez megjegyzés kerül Claude-nak.
- Nyitott: a 0.0.62–0.0.65 buildje (a Start menüs FusionAI és a Drive-javítás miatt) és a fusion-drive ellenőrzés.

## 2026-10-29 18:10 — webes Claude: 0.0.64 (Visszavonás)
- ZBook-próba (István, 17:54): a Claude a `docs/ATADAS.md` végére Bash-sel (`printf >>`) írt, a Visszavonás azt írta
  „visszavonva”, de a sor megmaradt — a Claude Code `rewind_files`-a csak az Edit/Write-ot követi.
- Javítás: minden kérés előtt pillanatkép (dedupe), a Visszavonás arra állítja vissza a munkafát, és ellenőrzi:
  „Visszavonva” csak akkor, ha a munkafa tényleg azonos; különben kiírja, mi maradt. Önteszt: TURN-BASH, UNDO ok.

## 2026-10-29 18:00 — webes Claude: 0.0.63
- A Commit ablak üres üzenetmezővel nyílt, ezért lett a 0.0.62 üzenete „p”. Most javaslattal nyílik: a README új
  változatsorából („0.0.N (mérföldkő): …”), különben a módosított fájlok neveiből; átírható. Önteszt: COMMIT-SUGGEST ok.

## 2026-10-29 17:45 — a teljes kör a ZBookon (István + FusionAI)
- A FusionAI a „Kimenet → Claude” gombbal elemezte a munkamenet naplóját (nincs valódi hiba, csak zaj), és jóváhagyással
  megcsinálta a 0.0.62-t: `fusion-drive.service` — a `fusermount3 -uz` csak akkor fut, ha a `~/GoogleDrive` csatolva van.
- Commit a FusionAI Commit gombjával, push a Push gombbal (a8e25a9; az üzenet véletlenül csak „p” — a történetet nem
  írjuk át). A ZBookon a Git-szerző és a GitHub-token (fine-grained, Fuzio + solidcraft, Contents írás,
  `credential.helper store`) beállítva.
- Nyitott: a 0.0.62 buildje és a ZBook-próba (`journalctl --user -b -u fusion-drive | grep fusermount` üres);
  a Visszavonás és a munkamenet-folytatás próbája. A `proba-mentes` ág a ZBookon törölhető.

## 2026-10-29 este — webes Claude → ZBook: 0.0.61, a FusionAI 4. fázisa
- Gombok: Teszt, Naplók, Kimenet → Claude, Újraindítás…, Commit…, Push…, Beállítások (projektenkénti teszt- és
  újraindító parancs) — `docs/W3-fusionai.md` 6a. Önteszt (próba-Claude, helyi bare remote-tal): teszt ok / hiba,
  napló, commit szerző nélkül → érthető hiba, commit, push, a remote-on megjelenik — mind ok.
- István: a besorolás nem kérdez se túl sokat, se túl keveset (változatlan).
- Nyitott a ZBookon: a Visszavonás és a munkamenet-folytatás próbája; a 0.0.61 gombjainak próbája; Git-szerző beállítása.

## 2026-10-29 este — webes Claude → ZBook: a kiemelt jóváhagyás nem lehet megkerülhető
- ZBook-próba (István): a „commitold” kérésre a `git add proba.py && git commit …` lefutott (a commit csak a hiányzó
  Git-szerző miatt állt le). Nem biztos, hogy megjelent a piros ablak — ha nem, egy Claude Code-szabály magától
  engedte, és a FusionAI `can_use_tool`-ja meg sem kapta.
- Javítás: a FusionAI szabályai most **PreToolUse-horogként** is futnak (`fusion_ai_app.py: _pre_tool_use`): a tiltott
  tilos, a kiemelt mindig kérdez, bármit engedne a Claude Code magától. A próba-Claude ezt utánozza („megengedő
  szabály”); horog nélkül a DENY-AUTO és a COMMIT-DANGER próba elbukik, vele átmegy.
- **ZBookon igazolva (István, 17:20):** a javítás után a commit kérésére a piros ablak megjelenik, Elutasításra nincs commit.
- Tudnivaló: a Visszaállítás a pillanatkép óta keletkezett új fájlokat (pl. `proba.py`) szándékosan megtartja és
  felsorolja; a stagingből `git restore --staged proba.py` veszi ki.

## 2026-10-29 — webes Claude → ZBook: a FusionAI-beszélgetés összefoglalója (2026-10-26 … 29)
**Kérés (István):** natív QML „FusionAI” alkalmazás a Fúzióban, amelyből a hivatalos Claude Code a ZBookon, a helyi
Git-repókon dolgozik (hibakeresés, javítás, teszt, újraindítás; commit/push csak jóváhagyással), a saját Pro/Max
előfizetéssel, API-kulcs nélkül. Sorrend: felmérés → minimális prototípus → QML-felület → teljes munkafolyamat.

**Kész:**
- 0.0.60 (45e2b92): `desktop/ai/` — `fusion_ai_app.py` (háttér: Claude Agent SDK, külön asyncio-szál), `fusion_ai_core.py`
  (Claude Code / SDK keresése, jogosultsági besorolás, Git-állapot, diff, pillanatkép, visszaállítás), `qml/AI.qml`,
  `tests/fake-claude` (próba-Claude az önteszthez); `fusion-dev install|update|remove claude`; Start menü: Rendszer → FusionAI;
  leírás: `docs/W3-fusionai.md`.
- 2302ef4: `CLAUDE.md` (ezt a Claude Code minden munkamenet elején beolvassa).
- 9ea559f: az élesítés (`npm run deploy`, `wrangler deploy`, D1 `--remote`, KV/R2 írás) kiemelt jóváhagyással.
- A motoros projekthez (`~/Projektek/motoros-projekt`) István kapott egy `CLAUDE.md`-t (több klub, szuperadmin:
  `/superadmin/`, élesítés csak kérésre); annak a repónak nincs GitHub-távolija — javasolt: privát repó, hogy a
  webes Claude is lássa.

**Döntések / tények:**
- Előfizetés: a módosítatlan Claude Code-ba a saját fiókkal bejelentkezni megengedett (Anthropic dokumentáció); a
  FusionAI a tokent nem látja, bejelentkezés: `claude auth login` a Terminálban.
- Nincs D-Bus, nincs háttérszolgáltatás; a FusionAI Claude Code nélkül is elindul (kiírja, mi hiányzik).
- Jogosultság: olvasás a projektben magától; fájlmódosítás és parancs jóváhagyással; commit, push, sudo, telepítés,
  rendszer, élesítés kiemelten (piros, Enter = Elutasítás); a nem commitolt munkát eldobó Git-parancsok és a titkos
  fájlok tiltva. A felhasználói `~/.claude/settings.json` engedélyei a FusionAI-ban nem érvényesek.
- Visszaállítás: pillanatkép a munkamenet elején (`refs/fusion-ai/*`), Visszaállítás gomb, Visszavonás (utolsó kérés).
- A webes Claude a GitHubról látja a repókat, a helyi munkameneteket és a FusionAI memóriáját nem — ezért ez a napló.

**Ellenőrizve:** önteszt (próba-Claude) a fejlesztőgépen; a ZBookon a valódi Claude Code 2.1.311 bejelentkezve,
egy kérdés-válasz a `fusionos` repón (István képernyőképe, 2026-10-27).

**Nyitott (ZBook-próbák, sorban):** fájlmódosítás jóváhagyással (`proba.py`), parancs jóváhagyással, `git reset --hard`
magától elutasítva, commit kiemelt jóváhagyással (Elutasítás), Visszavonás és Visszaállítás, munkamenet folytatása
újraindítás után. Utána a 4. fázis: tesztfuttatás gomb, naplók, jóváhagyott újraindítás, commit/push gomb.

**Nem ide tartozik:** a SolidCraft (külön projekt, pihen; az utolsó javítások a fork `fuzio` ágán: 5175ce9 — K-tényező
hajlításonként, d503430 — NVIDIA 470: hálózás a CPU-n).

## 2026-10-29 — a napló indul (webes Claude)
- FusionAI 0.0.60 a ZBookon fut a valódi Claude Code-dal (2.1.311, claude.ai-bejelentkezés) — István képernyőképe, 2026-10-27.
- Az élesítő parancsok (`npm run deploy`, `wrangler deploy`, `wrangler d1 … --remote`, KV/R2 írás) a FusionAI-ban
  kiemelt (piros) jóváhagyást kérnek.
- Nyitott: a jóváhagyás / tiltás / visszavonás / munkamenet-folytatás próbái a ZBookon (`docs/W3-fusionai.md` 7. pont).
