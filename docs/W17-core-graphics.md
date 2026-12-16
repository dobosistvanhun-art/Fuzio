# W17 — Fusion Core: Graphics modul (0.0.100)

**István (2026-12-16, 21:08):** „Csináld meg a következő feladatot, aztán commit és push” — a jóváhagyott sorrendben
(Power, Hardware → Network → Devices → Storage → **Graphics** → Process) a Graphics.

## Mi készült
| Hol | Mi |
|---|---|
| `desktop/core/cpp/graphics.{h,cpp}` (új) | a Graphics modul: a Hardware Layer döntése a `/run/fusion/hardware/display.env`-ből (profil, állapot, meghajtó, Xorg-meghajtó, üzenet; shell-idézés), a kártyák (`/sys/class/drm/cardN`: meghajtó, PCI-azonosító, `boot_vga`) és a csatlakozók (`cardN-<név>`: `status`, `enabled`, az első `modes` sor). Események: a udev feldolgozott drm-jelzései (monitor be / ki), inotify a display.env mappáján; 300 ms-os összevonás |
| `desktop/core/cpp/fusiond.cpp` | a `/org/fusionos/Core/Graphics` út, a `Refresh` metódus; `Modules`: … Graphics … |
| `desktop/core/dbus/org.fusionos.Core.xml`, `docs/api/core.md` | `org.fusionos.Core.Graphics`: `Profile`, `ProfileName`, `Status`, `DriverState`, `XorgDriver`, `Message`, `Gpus a(sssb)`, `Outputs a(ssbbs)`, `ConnectedOutputs`, `Refresh()` |
| `desktop/shell/fusion_shell.py` | `start_core_gfx`: értesítés „Külső kijelző csatlakoztatva: HDMI-A-1 (2560x1440 — beállítás: Beállítások → Kijelző)” / „… leválasztva” (a gép saját eDP / LVDS / DSI kijelzőjére nem); a fedél lecsukásakor a kijelzők száma a Core-ból (az `xrandr --query` csak tartalék) |
| `desktop/lib/fusion/core.py`, `fusion-selftest`, `build/steps/test.sh` | `graphics=ok:<csatlakoztatott kijelzők>`; a build `test` lépése futtatja az új tesztet |
| `tests/fusion-core-graphics-test.py` (új) | hamis `/sys/class/drm` (nouveau, 10de:0ff6, eDP-1 + HDMI-A-1, renderD128) és display.env: profil / állapot / üzenet idézéssel, kártya, csatlakozók, monitor be / ki, a display.env cseréje (átnevezéssel, ahogy a hwprobe írja), nincs fölösleges jelzés — 7/7 |

GPU-órajel nincs a modulban: a nouveau a debugfs-ben adja (`/sys/kernel/debug/dri/…`), az root-jogot kér, a Core
felhasználói szolgáltatás. A GPU hőmérséklete a Hardware modulban van (`GpuTemp`).

## Kipróbálva (a felhőben)
- `build/fusion-build core` (Ubuntu 24.04 chroot) — a kapott `fusiond-cpp`-vel: Graphics 7/7, Devices 10/10,
  Storage 7/7, Network 7/7, szerződés 17/17.
- A Shell grafikai ága (PyQt6) a valódi `fusiond-cpp` ellen, hamis HDMI-csatlakozóval: be → „Külső kijelző
  csatlakoztatva: HDMI-A-1 (2560x1440 …)”, ki → „… leválasztva”; `ConnectedOutputs` 1.

## Nem ellenőrzött (a ZBookon kell)
- Valódi külső monitor (VGA / DisplayPort a ZBookon) be / ki: az értesítés, a nouveau csatlakozóinak nevei.
- A fedél lecsukása külső monitorral (a gép saját kijelzője nem kapcsol ki).
- QEMU-s build-teszt.

## Visszavonás
`fusion core use python` — a Python-változatban nincs Graphics modul, a Shell a fedélnél az xrandr-t használja,
külső kijelző értesítés nincs.
