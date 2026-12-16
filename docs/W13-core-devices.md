# W13 — Fusion Core: Devices modul és a gép Wi-Fi-gombja (0.0.96)

**István (2026-12-16):** „minden OK, de most tűnt fel, hogy a Wi-Fi fizikai gombra nem reagál — mehetünk tovább,
közben ezt is nézzük meg.” A jóváhagyott sorrendben a Network után a Devices jön.

## Mi készült
| Hol | Mi |
|---|---|
| `desktop/core/cpp/devices.{h,cpp}` (új) | a Devices modul: a szerepek a `.role` fájlokból, a jelenlét a `/dev/fusion/<szerep>` linkekből inotify-jal (`QFileSystemWatcher`; amíg a `/dev/fusion` nincs meg, a `/dev`-et figyeli), a meghajtók a `/proc/self/mounts` POLLPRI-jelzésére; 150 ms-os összevonás, lekérdező időzítő nincs |
| `desktop/core/cpp/fusiond.cpp` | a Devices a `/org/fusionos/Core/Devices` úton; `Modules`: Devices, Hardware, Network, Power. **Javítás:** egy még nem ismert tulajdonság mindig beíródik — eddig az üres egyedi lista (pl. `Media = []`, `Wired = []`) a hiányzó értékkel „egyenlőnek” számított, és kimaradt a `GetAll`-ból |
| `desktop/core/dbus/org.fusionos.Core.xml`, `docs/api/core.md` | az `org.fusionos.Core.Devices` felület: `Roles a(ssbs)`, `Media a(ss)` |
| `desktop/shell/fusion_shell.py` | `start_core_dev`: az eszközök és a meghajtók a Core jelzéseiből (`apply_devices` — az értesítések változatlanok); a 2 mp-es ütem csak a fedél állapotát olvassa; a Core nélkül a régi lekérdezés marad. Wi-Fi: kikapcsoláskor „Wi-Fi kikapcsolva” értesítés (nem „a kapcsolat megszakadt” 30 mp múlva) |
| `build/config/build.conf` | `EXTRA_MODULES`: `wireless-hotkey` (HP: a HPQ6001 ACPI-eszköz KEY_RFKILL-t küld, a kernel rfkill-input kapcsolja a rádiókat), `hp-wmi`, és általános laptoptámogatásként `intel-hid`, `intel-vbtn`, `thinkpad_acpi`, `ideapad-laptop`, `asus-nb-wmi`, `dell-wmi`, `dell-laptop`, `acer-wmi` — a 6.8-as képben a modules-extra hozta őket, a 7.0-s válogatásból kimaradtak |
| `desktop/lib/fusion/core.py`, `fusion-selftest`, `build/steps/test.sh` | `devices=ok:<szerepek száma>`; a build `test` lépése futtatja az új tesztet |
| `tests/fusion-core-devices-test.py` (új) | hamis szerepmappa és `/dev/fusion`: indulás (nincs `/dev/fusion`), a mappa létrejötte + csatlakozás, lecsatolás, új `.role`, meghajtó csatolása / leválasztása (tmpfs, rootként), nincs fölösleges jelzés — 9/9 |

## Kipróbálva (a felhőben)
- `build/fusion-build core` (Ubuntu 24.04 chroot, Qt 6.4) — figyelmeztetés nélkül fordult; a kapott `fusiond-cpp`-vel:
  Devices 9/9, Network 7/7, szerződés 17/17.
- A Shell Devices-ága (PyQt6) a valódi `fusiond-cpp` ellen: „eszközök: a Fusion Core jelzéseiből”, a lézer
  csatlakozása jelzésből megérkezett (`present: True, dev: ttyUSB0`).
- A tíz új modul megvan a 7.0-s `modules.dep`-ben.

## Nem ellenőrzött (a ZBookon kell)
- **A Wi-Fi-gomb**: a gomb megnyomása → a felső sávon „kikapcsolva” + értesítés; újra → visszakapcsol. Ha nem
  reagál: `lsmod | grep -E 'wireless_hotkey|hp_wmi'`, `rfkill list`, és a gomb megnyomása után:
  `journalctl -k -b | grep -i -E 'rfkill|hotkey|hp.wmi'`.
- A valódi udev-linkek (lézer / nyomtató ki-be), pendrive be / ki, a fedél (ébren tartás csatlakoztatott eszközzel).
- A QEMU-s build-teszt.

## Visszavonás
`fusion core use python` — a Python-változatban nincs Devices modul, a Shell visszaáll a 2 mp-es lekérdezésre.
A modulok: a `build.conf` `EXTRA_MODULES` sorából törölhetők.
