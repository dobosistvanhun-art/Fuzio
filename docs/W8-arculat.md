# W8 — arculat István látványterve szerint (0.0.88)

**István (2026-12-16):** látványtervet küldött (lila–kék hullámos háttér, áttetsző, elmosott panelek, nagyobb dokk,
színes lekerekített ikonok, programtár oldalsávval, kör alakú mérők, áttekintő 2×2). Döntések: „Kezdheted”, a
kiemelőszín alapból a képen látható lila. A tervezett sorrend: **0.0.88** arculat (ez), **0.0.89** saját színes
ikonkészlet, **0.0.90** rendszerfigyelő és Hardver-oldal a Beállításokban.

## Mi változott

| Hol | Mi |
|---|---|
| `tools/make-wallpapers.py` (új), `desktop/wallpapers/*.jpg` (új) | saját háttérképek (numpy + PIL: hullámzó szalagok sötét átmeneten, 2560×1440): `ibolya`, `ocean`, `ej`. Újrarajzolás: `python3 tools/make-wallpapers.py` (a Fejlesztődobozban; a képbe csak a JPEG-ek kerülnek) |
| `desktop/lib/fusion/style.py` | új kulcsok: `wallpaper` (ibolya / ocean / ej / sima), `blur`; alap kiemelőszín `#8b7cf6` (Ibolya); `glass_active()`: áttetsző panelek csak bekapcsolt kompozitornál, ha a profil engedi ÉS fut a picom (enélkül az átlátszó rész fekete lenne); a QML-nek `glass`, `blur`, `wallpaper`; a picom-konfigban elmosás (`dual_kawase`, csak `glx` módban; a programok ablakai mögött nem, csak a Fúzió Shell / Fúzió nevű ablakok mögött) |
| `desktop/bin/fusion-style` | `set wallpaper <id>`, `set blur be|ki`; az állapotban háttérkép, elmosás, üveg; az `apply` nem hal el, ha a `jwm` vagy a `fusion-shell` nincs meg |
| `desktop/qml/FusionUI/Theme.qml` | `glass`, `blur`, `glassBg`, `glassBar`, `glassCard`, `glassBorder`, `wallpaper` (elmosás nélkül tömörebb üveg, hogy a mögötte levő szöveg ne zavarjon) |
| `desktop/shell/fusion_shell.py` | a Shell ablakai üvegnél átlátszó felületet kapnak (alfa-csatorna **és mélységpuffer**: egy üres `QSurfaceFormat`-ból a mélységpuffer kimaradt, és a Qt Quick az átlátszó téglalapot a képek fölé rajzolta — ez a próbánál derült ki); az irányítópult ablaka az egész képernyőn, mindig látszik (a háttérkép a felső sáv és a dokk mögé is kell), a kártyák csak bekapcsolt irányítópultnál; `topBand`; nagyobb programtár-ablak |
| `desktop/shell/dashboard.py` | `on` (QML-ből látható), `tempC` a hőfok-mérőhöz |
| `desktop/shell/qml/Desktop.qml` | háttérkép (kitöltő vágással), áttetsző kártyák, a Rendszer kártyán kör alakú mérők (Canvas-gyűrű); a tartalom a felső sáv alatt kezdődik |
| `TopBar`, `Dock`, `DockMenu`, `Launcher`, `Library`, `Overview`, `PowerPopup`, `NotifyCenter`, `Calendar`, `SoundPopup`, `ClipHistory` | üveg-háttér és -keret, lekerekített felugrók |
| `desktop/shell/qml/Dock.qml`, `desktop/lib/fusion/x11.py` | nagyobb dokk: 54 px-es cellák, 40 px-es ikonok, a dokk 64 px, a sáv `DOCK_HEIGHT = 78` |
| `desktop/shell/qml/Library.qml` | balra oldalsáv (Összes, Gyakran használt, csoportok darabszámmal); a programok színes, lekerekített négyzetes alapon (a programból számolt árnyalat) — a saját ikonkészlet a 0.0.89-ben jön |
| `desktop/shell/qml/Overview.qml`, `rootfs/overlay/etc/jwm/system.jwmrc` | négy asztal 2×2-ben (`<Desktops width="2" height="2">`), az áttekintő rácsban; nyilak fel / le is; Ctrl+Alt+↑ / ↓ váltás, Ctrl+Alt+Shift+↑ / ↓ ablak át |
| Beállítások → Asztal → Megjelenés (`display.py`, `DesktopPage.qml`) | háttérkép-választó (kicsinyített képek), Elmosás kapcsoló (csak OpenGL-kompozitornál választható) |
| `rootfs/customize.sh` | a `wallpapers` mappa a képbe |
| `fusion-selftest`, `build/steps/test.sh` | `FUSION-M6: ARCULAT wallpaper=ibolya glass=igen file=van desktops=4`; `dock=78`; `DESKTOPS count=4 … shell=1/4` |

## Kipróbálva (a felhőben, nem a ZBookon)
- Xvfb 1600×900 + JWM 2.4.4 (a rendszer `system.jwmrc`-je) + picom XRender módban + Fúzió Shell, saját HOME-mal:
  képernyőképek az asztalról (háttérkép, kártyák, kör alakú mérők), a programtárról, az indítóról, az áttekintőről
  (négy asztal, ablak a 4. asztalon), a Beállítások Asztal oldaláról; háttérkép-csere (`fusion-style set wallpaper
  ocean`) után a Shell az új képpel indul.
- Asztalpróba: `count=4 moved=3 cur=3 shell=3/4`.
- `jwm -p`: a konfiguráció hibátlan (csak a próbakörnyezetben hiányzó include-ra figyelmeztet).
- picom: a `glx`-es konfig betöltődik (XRender alatt csak az elmosás-módra figyelmeztet, ez várt), az `xrender`-es
  figyelmeztetés nélkül.
- Beállítások `--selftest`: `QML ok`, `SLOTS used=121 ok`; `tests/hwprobe-test.sh` 43/43, `tests/fusion-api-test.py` 79/79.

## Nem ellenőrzött (a ZBookon kell)
- Az elmosás a valódi OpenGL-es picommal (Nouveau, `glx`): sebesség, rajzolási hiba, a 2560×1440-es kép betöltési ideje.
- Hogy a 470-es (tartalék) meghajtóval is rendben van-e az áttetsző felület.
- A teljes QEMU-s build-teszt (`build/fusion-build build`) nem futott a felhőben.

## Visszavonás
- Futó rendszeren: Beállítások → Asztal → Megjelenés → Kompozitor ki (az üveg is kikapcsol, tömör panelek), vagy
  `fusion-style set blur ki`, `fusion-style set wallpaper sima`.
- A forrásban: a 0.0.87-es commit (`d173249`) állapota.
