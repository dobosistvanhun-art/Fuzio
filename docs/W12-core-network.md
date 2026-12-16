# W12 — Fusion Core: Network modul (0.0.95)

**István (2026-12-16):** a Core nyelve C++, a modulok sorrendje: Network → Devices → Storage → Graphics → Process.
A 0.0.94-es ZBook-mérés (ébresztés 240/299 → **52/52 /perc**, C++: PSS 3,3 MB, 10 ms processzoridő / perc) után
jöhetett az első új modul.

## Mi készült
| Hol | Mi |
|---|---|
| `desktop/core/cpp/network.{h,cpp}` | a Network modul: az iwd jelzéseiből (ObjectManager, PropertiesChanged; 80 ms-os összevonás), jelerősség az iwd SignalLevelAgent-jéből (-60/-67/-74/-82 dBm → 4…0), címek és vezetékes csatolók rtnetlink-jelzésre (`getifaddrs`, alfolyamat nélkül); tartalék: 30 mp-es jelerősség-lekérdezés, ha az ügynök nem regisztrálható |
| `desktop/core/cpp/fusiond.cpp` | a Network a `/org/fusionos/Core/Network` úton; `Modules`: Hardware, Network, Power |
| `desktop/core/dbus/org.fusionos.Core.xml`, `docs/api/core.md` | az `org.fusionos.Core.Network` felület (Available, WifiDevice, WifiPowered, WifiState, Ssid, SignalLevel, WifiIp, Wired `a(sss)`, Online) |
| `rootfs/overlay/usr/share/dbus-1/system.d/fusion-core.conf` | az iwd (root) hívhatja a fusiond jelerősség-ügynökét |
| `desktop/shell/fusion_shell.py` | a felső sáv Wi-Fi-je és a Wi-Fi-értesítések a Core jelzéseiből (`start_core_net`, QtDBus); a Core / a modul nélkül (pl. Python-változat) az 5 mp-es lekérdezés marad; a „kapcsolat megszakadt” értesítés türelmi ideje (30 mp) időzítővel, ütem nélkül |
| `desktop/core/fusiond.py` | a Python-változat csak a saját moduljait jegyzi be (a szerződésben már a Network is benne van) |
| `desktop/lib/fusion/core.py` | `selftest()`: `network=ok:<Wi-Fi-állapot>` |
| `tests/fusion-core-network-test.py` (új) | hamis iwd egy hamis rendszerbuszon: indulási állapot, az ügynök regisztrációja a küszöbökkel, 3 → 4 oszlop jelzésből, bontás (nincs SSID, nincs jel), újrakapcsolódás (az ügynök újra regisztrál), az iwd eltűnése — 7/7; a build `test` lépése is futtatja |
| `fusion-selftest`, `build/steps/test.sh` | `FUSION-CORE: … session=ok:cpp network=ok:…` |

## Kipróbálva (a felhőben)
- `tests/fusion-core-network-test.py` 7/7 a build-chrootban fordított `fusiond-cpp`-vel; `tests/fusion-core-test.py` 17/17.
- A Shell Xvfb-ben a hamis iwd-vel: „Wi-Fi: a Fusion Core jelzéseiből (nincs 5 mp-es lekérdezés)”; a felső sávon
  „Otthon”, 3 oszlop; a hamis iwd bontás / visszakapcsolás → a Shell naplója: „rövid megszakadás (6 mp),
  visszakapcsolódott: Otthon” (jelzésből).

## Nem ellenőrzött (a ZBookon kell)
- A valódi iwd: az ügynök regisztrációja (D-Bus-szabály), a jelerősség változása mozgás közben, a router
  ki-/bekapcsolása, a Wi-Fi ki-/bekapcsolása a Beállításokban.
- A QEMU-s build-teszt.

## Visszavonás
`fusion core use python` — a Python-változatban nincs Network modul, a Shell visszaáll az 5 mp-es lekérdezésre.
