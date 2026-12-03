# DOS-játékok (0.0.82)

István kérése (2026-12-03): egy Fúzió-modul, ami rendesen futtatja az MS-DOS-játékokat, eléri a Tárhelyet és a
Letöltéseket, a háttérben zajló dolgokat (DOS-parancssor, DOSBox-beállítás) nem kell látni, és Norton
Commander-szerű a felülete.

## Felépítés
- `desktop/games/dos/fusion_dos.py` — háttér és önteszt; `qml/Dos.qml` — a felület (NC-színek, kettős keret,
  funkcióbillentyű-sor). Indító: `fusion-dos` (`rootfs/customize.sh`), Start menü: `desktop/apps.json` (`dos`, Játékok).
- Futtató: **DOSBox 0.74-3** (`rootfs/packages.list`: `dosbox`, noble universe). A DOSBox Staging a noble-ben nincs.
- A játékok: `~/DOS-játékok/<név>/` (a DATA-n, a mentés része); a beállítás a mappában: `.fusion-dos.json`
  (cím, indító, paraméterek, sebesség, teljes képernyő, utolsó játék).
- Indításkor a `~/.config/fusion/dos/dosbox-futas.conf` készül: C: = a játék mappája (ha az indító mappáinak a neve
  nem DOS-név, akkor az indító mappája), CD-kép (`.cue` / `.iso`) D:-ként, Sound Blaster 16 (A220 I7 D1 H5),
  `@echo off`, a MOUNT üzenetei `> nul`, `cls`, a program, `exit`. A DOSBox kimenete: `~/.cache/fusion/dos/dosbox.log`.
- Telepítés: a tömörítvény (zip, tar: Python; 7z: a `7z`) egy rejtett ideiglenes mappába bomlik ki a könyvtáron
  belül, az egyetlen felső mappa „kibontva”, a tömörítvényen kívülre mutató tagok kihagyva. Az indító: a gyökérben a
  nem-segédprogram (telepítő, hangbeállító, DOS4GW stb. kizárva), a mappa nevéhez hasonló, .exe > .com > .bat.

## Kezelés (Tab nélkül)
Enter indítás / megnyitás / telepítés · ← → panelváltás · Backspace feljebb · F2 hangbeállító (SETUP/SOUND) ·
F3 a mappa a Fájlkezelőben · F4 beállítás (↑ ↓ sorok, ← → érték) · F5 telepítés · F6 átnevezés · F8/Del törlés
(lomtárba) · F9, Alt+F1/F2 meghajtó · F10 kilépés. Játék közben: Alt+Enter, Ctrl+F10 (egér), Ctrl+F9 (kilépés).

## Ellenőrzés
- `fusion-dos --selftest [mappa]` → `FUSION-DOS: … RESULT ok`: zip-telepítés (egy felső mappa, kívülre mutató tag
  kihagyva), indító- és hangbeállító-felismerés, névütközés, mappa-telepítés hosszú nevű almappával (.bat), a DOSBox
  beállítása, a könyvtár, **egy valódi DOSBox-futás** (ablak és hang nélkül: a .bat fájlt ír, a DOSBox magától
  kilép), a felület betöltése. A rendszer önteszében: `FUSION-DOS` sorok (`build/steps/test.sh` ellenőrzi).
- Felhőben (Ubuntu 24.04, DOSBox 0.74-3, 2026-12-03): az önteszt ok; a felület képernyőképen; billentyűvel
  (→ ↓ Enter) a zip telepítése a Játékaim közé.
- **Nem próbált:** valódi DOS-játék (grafika, hang, egér, teljes képernyő) a ZBookon, NVIDIA 470 + OpenGL-kimenettel.
  Ha a teljes képernyő gondot okoz: F4 → Teljes képernyő: nem.
