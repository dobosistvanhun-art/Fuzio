# W7 — COSMIC-szerű asztal X11-en (0.0.87)

**István döntése (2026-12-15):** a COSMIC asztal csak Wayland alatt fut; a Fúzió marad X11 + JWM, de a Fúzió Shell
úgy nézzen ki és úgy működjön, mint a COSMIC. Választott elemek: megjelenés, felső sáv + alsó dokk, indító és
programtár, munkaterület-áttekintő (automatikus csempézés: nem). A COSMIC-ból csak az ötlet — kód, ikon, kép nem.

## Mi változott

| Hol | Mi |
|---|---|
| `desktop/shell/qml/TopBar.qml` (új; az ablak neve „Fusion Panel” maradt) | felső sáv, 34 px foglalás: asztal-pöttyök (kattintás: áttekintő, görgetés: váltás), Programok, óra + dátum középen (naptár), eszközök, meghajtók, Wi-Fi, hang, értesítések, kikapcsolás |
| `desktop/shell/qml/Dock.qml`, `DockMenu.qml` (új) | lent középen lebegő dokk a 66 px-es sávban: programtár-gomb, rögzített kedvencek (`~/.config/fusion/dock.json`, alap: Fájlkezelő, Terminál, LightBurn, Lézer, Beállítások), futó programok programonként csoportosítva, 1–3 pötty az ablakoknak. Bal gomb: indítás / előre hozás (több ablaknál a következő; az egyetlen aktív kis méretre), középső: új ablak, görgetés: ablakok között, jobb gomb: menü (ablakok, új ablak, rögzítés / levétel, balra / jobbra, bezárás) |
| `desktop/shell/qml/Launcher.qml` (a régi `StartMenu.qml` helyett) | indító középen (Super, Alt+F1): kereső (programok, beállítás-oldalak, fájlok), üresen a gyakran használtak |
| `desktop/shell/qml/Library.qml` (új) | programtár (Super+A, dokk, felső sáv): rács, csoport-fülek (PageUp / PageDown), nyilak, Enter; jobb gomb: rögzítés a dokkra, csoport |
| `desktop/shell/qml/Overview.qml` (új) | áttekintő (Super+W, felső sáv pöttyei): az asztalok kicsinyített képe és ablakai; kattintás: váltás / előre hozás; ablak áthúzása másik asztalra; ← / →, Enter, Esc. A nem aktuális asztal képe az utolsó ott-tartózkodáskor (váltáskor, 15 mp-enként) készült |
| `desktop/shell/qml/PowerPopup.qml` (új) | felhasználó, verzió, Beállítások, kijelző ki, kijelentkezés, újraindítás, leállítás (második kattintásra) |
| `desktop/shell/fusion_shell.py` | az új ablakok, egy réteg egyszerre (indító / programtár / áttekintő), Super→Super+A/W váltás (a JWM a Super lenyomására már megnyitja az indítót), dokk-modell, asztalképek; jelzések: SIGRTMIN+1 programtár, +2 áttekintő |
| `desktop/shell/fusion-shell` | `library`, `overview` parancs |
| `desktop/lib/fusion/x11.py` | `setup_panel(xid, magasság, "top"\|"bottom")`, `TOPBAR_HEIGHT`, `DOCK_HEIGHT` |
| `desktop/lib/fusion/style.py` (új), `desktop/bin/fusion-style` (új) | megjelenés: kiemelőszín (8), sarkok (Kerek / Kicsit kerek / Szögletes), kompozitor be / ki; a picom-beállítás és a JWM-keret generálása (`~/.cache/fusion/style/`), a picom indítása |
| `desktop/qml/FusionUI/Theme.qml`, `desktop/lib/fusion_ui.py` | a `Theme.accent`, `accentDim`, `radius` a `fusionStyle` környezeti tulajdonságból — minden Fúzió-program |
| `rootfs/overlay/etc/jwm/system.jwmrc` | `<Include>$HOME/.cache/fusion/style/jwm-style.xml</Include>` (középre igazított cím, az aktív keret a kiemelőszínnel); Super+A, Super+W |
| `rootfs/overlay/usr/lib/fusion/session/xinitrc` | `fusion-style session` a JWM előtt |
| `hardware/profiles/*.profile` | `session.compositor`: NVIDIA (Nouveau, 470), Intel → `glx`; VM-ek, általános → `xrender`; firmware framebuffer → `off` |
| `rootfs/packages.list` | `picom` |
| Beállítások → Asztal | MEGJELENÉS: kiemelőszín, sarkok, kompozitor; a billentyűk listája frissítve |

Billentyűk (a Tab sehol): Super indító · Super+A programtár · Super+W áttekintő · Ctrl+Alt+← / → asztalváltás ·
Ctrl+Alt+Shift+← / → ablak át · Esc bezár.

## Kipróbálva (felhőben, Xvfb + JWM 2.4 + picom 10, xrender)

- a Shell elindul, a felső sáv, a dokk, az indító, a programtár, az áttekintő, a kikapcsolás-felugró és a dokk menüje
  megjelenik (képernyőképek); Super → Super+A váltás; ablak áthúzása a 2. asztalról az 1.-re (XTest), asztalválasztás
  kattintással; a dokk csoportosít (3 terminál egy ikonon, 3 pötty);
- narancs kiemelőszín + „Kicsit kerek”: a Shell és a programok átveszik;
- a picom a generált beállítással fut, a JWM a stílusfájlt beolvassa (a `~` jelet a JWM nem bontja ki, a `$HOME`-ot igen);
- `hwprobe-test.sh` 43/43, a Beállítások öntesztje (QML ok, SLOTS ok).

**Nem kipróbált:** a ZBook (Nouveau + picom `glx`: sebesség, rajzhibák, videó, LightBurn), a 470-es tartalék a
kompozitorral, a QEMU-önteszt, a valódi Super-billentyű (JWM) sorrendje.

## Ellenőrzés a ZBookon

1. Belépés után: felső sáv, dokk, lekerekített ablaksarkok és árnyék.
2. Super → indító, gépelés, Enter; Super+A → programtár, jobb gomb egy programon → „Rögzítés a dokkra”.
3. Super+W → áttekintő; egy ablakot húzz át a 2. asztalra; kattints a 2. asztalra.
4. Dokk: a Terminál ikonon jobb gomb → Új ablak; több ablaknál a bal gomb sorban hozza előre őket.
5. Beállítások → Asztal → Megjelenés: kiemelőszín, sarkok, kompozitor ki / be.
6. LightBurn vászon, SolidCraft forgatás, Firefox-videó a kompozitorral — ha akad / villog: kompozitor ki, és írd meg.
7. `fusion-style` (állapot), `cat ~/.local/share/fusion/picom.log`.

## Visszavonás

Kompozitor nélkül: Beállítások → Asztal → Megjelenés → Kompozitor ki (vagy `fusion-style set compositor ki`).
Az egész: a 0.0.86-os `.fupd`.
