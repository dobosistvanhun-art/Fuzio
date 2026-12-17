# Fusion Core — a szerződés (API 1, 0.0.93)

Az architekturális audit (0.0.87, István elfogadta) javaslata: a Fusion Core **szerződés** — nyelvtől független
D-Bus-felületek —, amelyet egy munkamenet-szolgáltatás (**fusiond**) szolgál ki, és amely a Shell mostani
lekérdezéseit (500 ms – 15 s-os időzítők, alfolyamatok) **eseményekre** cseréli. Az első lépés: a szerződés és
egyetlen modul (Hardware + Power) kétféle megvalósításban — Python (A) és C++ (B) —, összemérve a ZBookon; a mérés
dönti el a Core nyelvét.

Gépi leírás: `desktop/core/dbus/org.fusionos.Core.xml` (a D-Bus introspekciós formátuma). Ez a fájl a szabály:
mindkét megvalósítás ezt szolgálja ki (a `Introspect` válasza is ebből jön), a szerződés-teszt
(`tests/fusion-core-test.py`) mindkettőn ugyanazt ellenőrzi.

## Busz, név, utak

| | |
|---|---|
| busz | munkamenet (session) — a felhasználó saját adatai és eszközei; a root-műveletek továbbra is a `fusion-admin` kapun át (D2) |
| név | `org.fusionos.Core` |
| indulás | D-Bus-aktiválással (az első kérés elindítja): `/usr/share/dbus-1/services/org.fusionos.Core.service` → systemd felhasználói egység `fusion-core.service` (`Restart=on-failure`) → `/usr/lib/fusion/desktop/core/fusiond` |
| megvalósítás | `~/.config/fusion/core-impl` = `cpp` (alap, 0.0.94) vagy `python`; `fusion core use python|cpp` |
| `/org/fusionos/Core` | `org.fusionos.Core` — a szolgáltatás maga |
| `/org/fusionos/Core/Power` | `org.fusionos.Core.Power` — energiaellátás |
| `/org/fusionos/Core/Hardware` | `org.fusionos.Core.Hardware` — hardver, hőmérők |

## Szabályok

1. **Változás = jelzés.** Minden tulajdonság változását a szabványos
   `org.freedesktop.DBus.Properties.PropertiesChanged` közli, **csak a ténylegesen változott** tulajdonságokkal.
   A kliens nem kérdez le időzítővel: egyszer `GetAll`, utána a jelzésekből frissít.
2. **Adatforrás.** Ahol a kernel jelez, az a forrás (Power: uevent, netlink `NETLINK_KOBJECT_UEVENT`, a
   `power_supply` alrendszer). Ahol nincs jelzés (hőmérők), a szolgáltatás mér ritkán — 5 mp-enként csak a fő
   hőmérőket (`CpuTemp`: a processzor-csomag, `GpuTemp`), 30 mp-enként mindet (`Temperatures`; 0.0.94: minden
   sysfs-olvasás ébreszt) —, és csak érdemi változásnál (≥ 1 °C) jelez. A becsült idő miatt a Power 60 mp-enként is
   újraolvas.
3. **Hiányzó adat** nem hiba: számnál `-1`, szövegnél `""`, állapotnál `"none"` (pl. akkumulátor nélküli gép).
4. **Hibanevek:** `org.fusionos.Core.Error.NotSupported` (ismeretlen metódus), `org.fusionos.Core.Error.Failed`
   (a művelet nem sikerült; a szöveg magyarul mondja, miért). A szabványos D-Bus-hibák (UnknownInterface,
   UnknownProperty, PropertyReadOnly) a tulajdonság-kezelésnél.
5. **Változatkezelés.** `ApiVersion` (most 1) csak nem visszafelé kompatibilis változásnál nő; új tulajdonság,
   metódus vagy jelzés hozzáadása nem töri a régi klienst, ezért nem emel változatot.
6. **Nyelvfüggetlen.** A felületen csak D-Bus-típusok vannak; JSON csak a ritkán kért, összetett leírásnál
   (`Hardware.Inventory`), ahol a mezők a `fusion hwinfo --json` mezői (`docs/api/cli.md`).

## org.fusionos.Core

| tag | típus | |
|---|---|---|
| `Version` | `s` | a Fúzió változata, pl. `0.0.93` |
| `ApiVersion` | `u` | a szerződés változata (1) |
| `Implementation` | `s` | `python` vagy `cpp` |
| `Modules` | `as` | a kiszolgált modulok: `["Devices", "Graphics", "Hardware", "Network", "Power", "Process", "Storage"]` (C++), `["Hardware", "Power"]` (Python) |
| `Ping() → s` | metódus | él-e; a válasz a megvalósítás neve (méréshez: oda-vissza késés) |

## org.fusionos.Core.Power

| tag | típus | |
|---|---|---|
| `HasBattery` | `b` | van-e akkumulátor |
| `OnAc` | `b` | hálózati tápon van-e |
| `Percent` | `i` | 0–100, `-1`: nincs akkumulátor |
| `State` | `s` | `charging`, `discharging`, `full`, `not-charging`, `unknown`, `none` |
| `Minutes` | `i` | becsült idő percben (merülésnél a lemerülésig, töltésnél a feltöltésig), `-1`: nincs becslés |
| `Health` | `i` | kapacitás a gyárihoz képest, %, `-1`: ismeretlen |
| `Summary` | `s` | egy sor magyarul, pl. `81 %, merül — még 4 ó 00 p, állapot: 80 % a gyárihoz képest` |
| `Refresh()` | metódus | azonnali újraolvasás (a változás jelzéssel jön) |

## org.fusionos.Core.Hardware

| tag | típus | |
|---|---|---|
| `CpuTemp` | `i` | a processzor legmagasabb hőmérséklete, °C, `-1`: nincs mérő |
| `GpuTemp` | `i` | a grafikus kártya hőmérséklete, °C, `-1`: nincs mérő |
| `Temperatures` | `a(ssd)` | minden hőmérő: (chip, címke, °C) — 30 mp-enként frissül |
| `Inventory() → s` | metódus | a gép leírása JSON-ban (= `fusion hwinfo --json`) |

## Döntések (István, 2026-12-16, a ZBook-mérés után)

- **A Core nyelve: C++.** A fusiond C++-változata az alap; a Python-változat megmarad tartaléknak és a szerződés
  összevetéséhez (`fusion core use python`). Mérés (ZBook, 60 mp): indulás 35 / 244 ms, PSS 4,5 / 14,7 MB,
  processzoridő 30 / 50 ms/perc, Refresh 0,8 / 2,0 ms (C++ / Python).
- **A modulok sorrendje jóváhagyva:** Power, Hardware (kész) → Network → Devices → Storage → Graphics → Process.

## org.fusionos.Core.Network (0.0.95, csak a C++-megvalósításban)

Forrás: az iwd jelzései a rendszerbuszon (ObjectManager `InterfacesAdded` / `InterfacesRemoved`, `PropertiesChanged`),
a jelerősséghez az iwd **SignalLevelAgent**-je (a fusiond `/org/fusionos/Core/SignalAgent` útján, küszöbök: -60 / -67 /
-74 / -82 dBm — ugyanazok, mint a `fusion_net.level`), a címekhez és a vezetékes csatolókhoz a kernel
**rtnetlink**-jelzései (`RTMGRP_LINK`, `RTMGRP_IPV4_IFADDR`) + `getifaddrs()`. Lekérdező időzítő nincs; ha az iwd nem
engedi az ügynököt, tartalékként 30 mp-enként a jelerősség (`GetOrderedNetworks`). D-Bus-szabály az ügynökhöz:
`/usr/share/dbus-1/system.d/fusion-core.conf`.

| tag | típus | |
|---|---|---|
| `Available` | `b` | elérhető-e az iwd |
| `WifiDevice` | `s` | a Wi-Fi-csatoló, pl. `wlan0` |
| `WifiPowered` | `b` | be van-e kapcsolva a rádió |
| `WifiState` | `s` | az iwd állapota (`connected`, `connecting`, `disconnected`, `roaming`, `disconnecting`), illetve `off` (kikapcsolt rádió), `none` (nincs Wi-Fi-eszköz), `unavailable` (nincs iwd) |
| `Ssid` | `s` | a kapcsolt hálózat neve |
| `SignalLevel` | `i` | 0–4 oszlop, `-1`: nincs kapcsolat |
| `WifiIp` | `s` | IPv4-cím előtaggal, pl. `192.168.1.23/24` |
| `Wired` | `a(sss)` | vezetékes csatolók: (név, állapot, IPv4-cím) |
| `Online` | `b` | van-e címmel rendelkező működő kapcsolat |

Kliens: a Shell (felső sáv, Wi-Fi-értesítések) 0.0.95 óta ebből frissül; ha a Core vagy a modul nem érhető el (pl. a
Python-változat fut), visszaáll az 5 mp-es lekérdezésre.

## org.fusionos.Core.Devices (0.0.96, csak a C++-megvalósításban)

Forrás: a szerepek a `.role` fájlokból (`FUSION_DEVICES_ROLES`, alap `/usr/lib/fusion/devices/roles`; kv-formátum,
mint a `fusion.devices`), a jelenlét a `/dev/fusion/<szerep>` linkekből (a udev-szabályok hozzák létre; `FUSION_DEV`),
**inotify**-jal (a `/dev/fusion` és a szerepek mappája; amíg a `/dev/fusion` nincs meg, a `/dev`), a meghajtók a
`/proc/self/mounts` **POLLPRI**-jelzésére (a csatolások változásakor), a `FUSION_MEDIA_DIR` (alap
`/run/media/<FUSION_MEDIA_USER>`) alatt. 150 ms-os összevonás; lekérdező időzítő nincs.

| tag | típus | |
|---|---|---|
| `Roles` | `a(ssbs)` | (szerep, név, csatlakoztatva-e, eszköz pl. `ttyUSB0`) — ugyanaz, mint a `fusion.devices.present()` |
| `Media` | `a(ss)` | a csatolt cserélhető meghajtók: (név, csatolási pont) |

Kliens: a Shell (csatlakoztatás / leválasztás értesítései, az irányítópult eszközei) 0.0.96 óta ebből frissül; a fedél
állapota (`/proc/acpi/button/lid`) továbbra is 2 mp-enként (felhasználói jogon nincs rá jelzés). Ha a Core vagy a modul
nem érhető el, a 2 mp-es lekérdezés marad.

## org.fusionos.Core.Storage (0.0.97, csak a C++-megvalósításban)

Forrás: a lemezek és partíciók a `/sys/block` alól (méret, cserélhető, csak olvasható), a címke, a fájlrendszer, a
GPT-név és a busz a udev adatbázisából (`/run/udev/data/b<major>:<minor>`: `ID_FS_LABEL_ENC`, `ID_FS_TYPE`,
`ID_PART_ENTRY_NAME`, `ID_BUS`), a csatolási pontok a `/proc/self/mounts`-ból, a szabad hely `statvfs`-sel.
Események: a udev **feldolgozott** jelzései (netlink, 2. csoport — ekkorra a udev-adatbázis már kész) a `block`
alrendszerre, a csatolások változása (POLLPRI); 300 ms-os összevonás; a szabad hely percenként (jelzés csak
változáskor). Kimarad: a boot-lemez és a `FUSION_*` partíciók (a `FUSION_DATA` kivétel: `kind = "data"`, név `DATA`),
hurok-, ram-, zram- és dm-eszközök, a fájlrendszer nélküliek, a swap, a LUKS, az LVM, a squashfs / erofs.
Tesztelhetőség: `FUSION_CORE_SYSFS`, `FUSION_CORE_UDEV`, `FUSION_CORE_RUN`, `FUSION_CORE_MOUNTS`.

| tag | típus | |
|---|---|---|
| `Volumes` | `a(sssssttb)` | (eszköz, név, fájlrendszer, csatolási pont vagy `""`, fajta `data` / `removable` / `internal`, méret bájt, szabad hely bájt — csatolatlannál 0, csak olvasható-e) |
| `Refresh()` | metódus | azonnali újraolvasás |

Kliensek: a Fájlok „Ez a gép” listája (0.0.97 óta ebből, és pendrive be / ki, csatolás után magától frissül; a
Core nélkül az `lsblk` marad), `fusion.core.volumes()`.

## org.fusionos.Core.Graphics (0.0.100, csak a C++-megvalósításban)

Forrás: a Hardware Layer döntése (`/run/fusion/hardware/display.env`, a `fusion-hwprobe` írja; shell-idézésű
`KULCS='érték'` sorok), a kártyák és a kijelző-csatlakozók a `/sys/class/drm` alól. Események: a udev feldolgozott
jelzései a `drm` alrendszerre (monitor be / ki), a display.env mappájának változása (inotify); 300 ms-os összevonás,
lekérdező időzítő nincs. GPU-órajel nincs: a nouveau a debugfs-ben adja, az root-jogot kér.
Tesztelhetőség: `FUSION_CORE_SYSFS`, `FUSION_CORE_RUN`.

| tag | típus | |
|---|---|---|
| `Profile`, `ProfileName` | `s` | a választott kijelzőprofil (pl. `nvidia-nouveau`) |
| `Status`, `DriverState`, `XorgDriver`, `Message` | `s` | a Hardware Layer állapota, a meghajtó állapota, az Xorg-meghajtó, az üzenet |
| `Gpus` | `a(sssb)` | (kártya, meghajtó, PCI-azonosító, elsődleges-e) |
| `Outputs` | `a(ssbbs)` | (csatlakozó pl. `eDP-1`, kártya, csatlakoztatva-e, bekapcsolva-e, javasolt mód) |
| `ConnectedOutputs` | `i` | a csatlakoztatott kijelzők száma |
| `Refresh()` | metódus | azonnali újraolvasás |

Kliens: a Shell — külső kijelző csatlakoztatása / leválasztása értesítés; a fedél lecsukásakor a kijelzők száma
(eddig `xrandr --query` alfolyamat). A Core nélkül marad az xrandr.

## org.fusionos.Core.Process (0.0.101, csak a C++-megvalósításban)

Forrás: `/proc/stat` (processzor, két mérés különbsége), `/proc/meminfo`, `/proc/loadavg`, `/proc/<pid>/stat`. A
`/proc`-nak nincs változásjelzése (a folyamat-értesítő netlink root-jogot kér), ezért itt mérés van, de **csak
feliratkozó mellett**: a `Subscribe()` hívó kapcsolatára, amíg az él (kilépéskor magától leiratkozik), 3 mp-enként;
feliratkozó nélkül nincs időzítő. A memória MiB-re kerekítve (kevesebb fölösleges jelzés).
Tesztelhetőség: `FUSION_CORE_PROC`, `FUSION_CORE_PROCESS_MS`.

| tag | típus | |
|---|---|---|
| `CpuPercent` | `i` | a processzor kihasználtsága, 0–100 |
| `Load1` | `d` | az 1 perces átlagterhelés |
| `MemTotal`, `MemUsed`, `SwapTotal`, `SwapUsed` | `t` | bájt (foglalt = összes − elérhető) |
| `ProcessCount`, `Subscribers` | `u` | a folyamatok, a feliratkozók száma |
| `Subscribe()`, `Unsubscribe()` | metódus | mérés kérése / visszavonása |
| `Processes()` | metódus → `a(uuussdt)` | (pid, szülő, uid, név, állapot, processzor-% az előző hívás óta, RSS) |

Kliensek: a Shell irányítópultja (a Processzor-kör a **valódi kihasználtság** — eddig az átlagterhelés / magok
száma —, és a memória); csak akkor iratkozik fel, ha az irányítópult látszik (be van kapcsolva, és nincs teljes
képernyős ablak az asztalon). A Feladatkezelő folyamatlistája (`fusion_tasks.Sampler`, a Core nélkül a saját
`/proc`-bejárása). `fusion.core.processes()`.

## A modulok

| modul | mit cserél le | forrás (esemény) | állapot |
|---|---|---|---|
| **Power** | a Shell 2 mp-es akku-lekérdezése | uevent | **0.0.93: kész (A, B)** |
| **Hardware** | a hőfok-lekérdezés, a `fusion hwinfo` | hwmon (5 mp, változáskor jelez) | **0.0.93: kész (A, B)** |
| **Network** | a Shell 5 mp-es `busctl`-hívásai (Wi-Fi) | iwd D-Bus-jelzései, SignalLevelAgent, rtnetlink | **0.0.95: kész (C++)** |
| **Devices** | a Shell 2 mp-es eszköz- és meghajtó-lekérdezése (lézer, nyomtató, pendrive) | inotify (`/dev/fusion`), a csatolások POLLPRI-jelzése | **0.0.96: kész (C++)** |
| **Storage** | a Fájlok `lsblk`-hívása (kötetek, pendrive, SD, DATA) | a udev feldolgozott jelzései, a csatolások POLLPRI-jelzése | **0.0.97: kész (C++)** |
| **Graphics** | a fedélnél az `xrandr`-hívás; a kijelzőprofil olvasása | a udev drm-jelzései, inotify (display.env) | **0.0.100: kész (C++)** |
| **Process** | az irányítópult Processzor-köre, a Feladatkezelő folyamatlistája | mérés csak feliratkozó mellett (3 mp) | **0.0.101: kész (C++)** |

## Kliensek

- **Python:** `fusion.core` (`status()`, `use()`, `selftest()`); Gio-val közvetlenül is (`gi.repository.Gio`).
- **QML:** `import Fusion.Core` — a C++ QML-modul (`desktop/core/cpp/fusioncore.*`): `Power` és `Hardware`
  singletonok (`available`, `percent`, `state`, `onAc`, `minutes`, `summary`, `cpuTemp`, `gpuTemp`,
  `temperatures`, `implementation`), a jelzésekre frissülnek, a szolgáltatás újraindulásakor újraolvasnak. A Shell
  irányítópultja (Rendszer kártya: akku, hőfok) ebből olvas, ha a modul betölthető (`CoreBridge.qml`).
- **Parancssor:** `fusion core [--json]`, `fusion core use python|cpp`, `fusion core selftest`, `fusion core bench`;
  `busctl --user introspect org.fusionos.Core /org/fusionos/Core/Power`.

## Mérés (a nyelvi döntés kapuja)

`fusion-core-bench [mp]` (= `fusion core bench`): mindkét megvalósítást saját, ideiglenes buszon indítja (a futó
rendszert nem zavarja), a valódi `/sys`-ből olvasnak. Méri: indulási idő, memória (RSS, PSS), ébresztések és
processzoridő üresjáratban, Ping / Refresh / GetAll késés. Az eredményt kiírja, és elmenti: `~/fusion-core-meres.txt`.
