# W14 — Fusion Core: Storage modul (0.0.97)

**István (2026-12-16):** a 0.0.96 a ZBookon működik (Wi-Fi-gomb, eszközök, pendrive) — „kezdheted” a Storage-t.

## Mi készült
| Hol | Mi |
|---|---|
| `desktop/core/cpp/storage.{h,cpp}` (új) | a Storage modul: a lemezek és partíciók a `/sys/block`-ból, címke / fájlrendszer / GPT-név / busz a udev adatbázisából (`/run/udev/data`), a csatolások a `/proc/self/mounts`-ból, a szabad hely `statvfs`-sel. Események: a udev feldolgozott jelzései (netlink 2. csoport, `SUBSYSTEM=block`), a csatolások POLLPRI-jelzése (300 ms-os összevonás); a szabad hely percenként |
| `desktop/core/cpp/fusiond.cpp` | a `/org/fusionos/Core/Storage` út, a `Refresh` metódus; `Modules`: … Power, Storage |
| `desktop/core/dbus/org.fusionos.Core.xml`, `docs/api/core.md` | `org.fusionos.Core.Storage`: `Volumes a(sssssttb)` (eszköz, név, fájlrendszer, csatolási pont, fajta, méret, szabad hely, csak olvasható), `Refresh()` |
| `desktop/lib/fusion/core.py` | `volumes()` (a Storage-ből, vagy `None`); a `selftest()`: `storage=ok:<kötetek száma>` |
| `desktop/files/fusion_files_backend.py` | a Fájlok „Ez a gép” listája a Core-ból (az `lsblk` csak tartalék), csatolt kötetnél „szabad: …”; a Core Storage jelzésére magától frissül, de csak ha a kötetek köre vagy a csatolások változtak (a percenkénti szabadhely-változás nem) |
| `fusion-selftest`, `build/steps/test.sh` | `FUSION-CORE: … storage=ok:…`; a build `test` lépése futtatja az új tesztet |
| `tests/fusion-core-storage-test.py` (új) | hamis `/sys/block`, udev-adatbázis és csatoláslista: a Fúzió saját partíciói, a swap és a hurokeszköz kimarad; DATA; belső NTFS csatolatlanul; pendrive bedugása (címke `\x20`-szal), csatolása (`\040`, csak olvasható, szabad hely), kihúzása; nincs fölösleges jelzés — 7/7 |

## Kipróbálva (a felhőben)
- `build/fusion-build core` (Ubuntu 24.04 chroot, Qt 6.4) figyelmeztetés nélkül; a kapott `fusiond-cpp`-vel: Storage 7/7,
  Devices 9/9, Network 7/7, szerződés 17/17.
- A Fájlok `volumes()` a valódi `fusiond-cpp` ellen (hamis pendrive): „STICK · vfat · 2,0 MB · szabad: …”, `drive-usb`;
  a csatolás megszűnése után a jelzésre egyszer frissült (`volumesChanged`). A Fájlok öntesztje (Core nélkül, `lsblk`): rendben.

## Nem ellenőrzött (a ZBookon kell)
- A valódi udev-jelzések (pendrive / SD-kártya be / ki), a udev-adatbázis olvasása felhasználóként, a valódi címkék
  (ékezetes, szóközös), a ZBook belső lemezei (a boot-lemez és a `FUSION_*` partíciók kimaradnak-e).
- A QEMU-s build-teszt.

## Visszavonás
`fusion core use python` — a Python-változatban nincs Storage modul, a Fájlok visszaáll az `lsblk`-ra.
