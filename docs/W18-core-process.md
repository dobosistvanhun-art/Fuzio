# W18 — Fusion Core: Process modul (0.0.101)

**István (2026-12-17):** „mehet az utolsó modul” — a jóváhagyott sorrend (Power, Hardware → Network → Devices →
Storage → Graphics → **Process**) utolsó tagja. Ezzel a Core mind a hét modulja kész.

## Mi készült
| Hol | Mi |
|---|---|
| `desktop/core/cpp/process.{h,cpp}` (új) | a Process modul: `CpuPercent` (a `/proc/stat` két mérésének különbsége), `Load1`, `MemTotal` / `MemUsed` / `SwapTotal` / `SwapUsed` (MiB-re kerekítve), `ProcessCount`, `Subscribers`; `Subscribe()` / `Unsubscribe()` (a hívó kapcsolatára; kilépéskor `QDBusServiceWatcher` iratkoztatja le); `Processes()` → `a(uuussdt)` |
| `desktop/core/cpp/fusiond.cpp` | a `/org/fusionos/Core/Process` út és a három metódus; `Modules`: … Process … |
| `desktop/core/dbus/org.fusionos.Core.xml`, `docs/api/core.md` | `org.fusionos.Core.Process` |
| `desktop/shell/dashboard.py`, `desktop/shell/fusion_shell.py` | az irányítópult Processzor-köre a Core `CpuPercent`-je (a valódi kihasználtság; eddig az átlagterhelés / magok száma), a memória a Core-ból; a Shell csak akkor iratkozik fel, ha az irányítópult látszik (be van kapcsolva, és az aktuális asztalon nincs ~teljes képernyős ablak) — 5 mp-enként dönt; a Core újraindulásakor újra feliratkozik |
| `desktop/lib/fusion_tasks.py` | a Feladatkezelő folyamatlistája a Core `Processes()`-éből (a C++ járja be a /proc-ot); nélküle a régi Python-bejárás, és 60 mp-ig nem próbálja újra a Core-t |
| `desktop/lib/fusion/core.py`, `fusion-selftest`, `build/steps/test.sh` | `processes()`; az önteszt `process=ok:<folyamatok száma>`; a build `test` lépése futtatja az új tesztet |
| `tests/fusion-core-process-test.py` (új) | hamis /proc: indulási értékek, feliratkozó nélkül nincs mérés, Subscribe → mér és jelez (75 % a különbségből), a feliratkozó kilépése → leiratkozás, utána nincs mérés, `Processes()` (szülő, uid, állapot, RSS, processzor-% az előző hívás óta) — 9/9 |

## Miért nem eseményvezérelt
A `/proc`-nak nincs változásjelzése; a folyamatok indulásáról / kilépéséről a netlink folyamat-értesítő tudna, de
az `CAP_NET_ADMIN`-t (root) kér, a Core felhasználói szolgáltatás. Ezért: mérés csak akkor, ha valaki nézi
(feliratkozás), különben a Core nem ébred.

## Kipróbálva (a felhőben)
- `build/fusion-build core` (Ubuntu 24.04 chroot) — a kapott `fusiond-cpp`-vel: Process 9/9 (háromszor), Graphics 7/7,
  Devices 10/10, Storage 7/7, Network 7/7, szerződés 17/17.
- Valódi /proc a felhőgépen: `GetAll` és `Processes()` rendben (81 folyamat).
- Az irányítópult ága (PyQt6) a valódi Core ellen: feliratkozás → Core szerint 1 feliratkozó, a memória „3,8 GB /
  15,3 GB”, terhelésre `CpuPercent 40` megjött; „eltakarva” → leiratkozás, Core szerint 0.
- A Feladatkezelő modellje: Core-ral és nélküle ugyanaz a 81 folyamat, ugyanazok a mezők; Core nélkül nincs várakozás.

## Nem ellenőrzött (a ZBookon kell)
- Az irányítópult Processzor-köre terhelés alatt (pl. egy fordítás közben), és hogy teljes képernyős ablaknál a Core
  nem mér (`fusion-core-bench` / `busctl --user get-property org.fusionos.Core /org/fusionos/Core/Process
  org.fusionos.Core.Process Subscribers`).
- A Feladatkezelő a Core-ral; QEMU-s build-teszt.

## Visszavonás
`fusion core use python` — a Python-változatban nincs Process modul: az irányítópult a régi (átlagterhelés-alapú)
kört mutatja, a Feladatkezelő maga járja be a /proc-ot.
