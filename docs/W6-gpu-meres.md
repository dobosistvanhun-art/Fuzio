# W6 — GPU-mérés: 470-es NVIDIA vagy Nouveau + NVK (0.0.84–0.0.86)

**Cél:** adatot gyűjteni a döntéshez, mielőtt a 470-es zárt driver lecserélődne. A 0.0.84 **nem cserél drivert**:
alapból továbbra is a 470 indul, a Nouveau csak az indítómenü „mérés: Nouveau” bejegyzésével.
A háttér és az elemzés: a projekt `Alaprendszer-vizsgalat.md` dokumentumának 7. fejezete („Nouveau + NVK a 470 helyett?”).

## Mi változott

| Hol | Mi |
|---|---|
| `rootfs/packages.list` | `mesa-vulkan-drivers` (NVK, Intel ANV/HASVK, RADV, lavapipe), `glmark2-x11`, `vkmark` |
| `build/steps/rootfs.sh` | a `libvulkan_asahi` (Apple) és a `libvulkan_gfxstream` (emulátor) kimarad (~14 MB) |
| `hardware/profiles/85-nvidia-nouveau.profile` | `vulkan.max = mesa` (volt: `none`) |
| `hardware/profiles/10-nvidia-kepler-470.profile` | `session.vk_icd = nvidia_icd.json` |
| `rootfs/overlay/usr/lib/fusion/session/xinitrc` | ha a profil ICD-t ír elő: `VK_DRIVER_FILES`, `VK_ICD_FILENAMES` erre, `NODEVICE_SELECT=1` |
| `fusion-admin gpu pstate list \| set <szint>\|auto` | a Nouveau órajel-szintje (debugfs); csak Nouveau mellett; a legfelső szint 0.0.85 óta csak `… lefagyhat` megerősítéssel |
| `fusion-gpumeasure` (`/usr/lib/fusion/bin`, `/usr/bin`) | a mérőprogram |
| `fusion-selftest`, `build/steps/test.sh` | `FUSION-GPU: CHECK rc=0 lines=…  icd=…` |
| `tests/hwprobe-test.sh` | új eset: Nouveau → `mesa`, 470 → csak `nvidia_icd.json` |

**Miért kell az ICD-rögzítés a 470-en:** a Mesa Vulkan-csomaggal a lavapipe (szoftveres Vulkan) is megjelenne
eszközként, és a Mesa eszközválasztó rétege minden Vulkan-programba betöltődne. Így a 470-es munkamenet pontosan azt
látja, amit eddig. A többi profil (Intel, VM, általános) a lavapipe-ot is látja: ahol eddig nem volt Vulkan, ott
most szoftveres Vulkan van (lassú, de működik).

**Az órajel-szint:** a Kepler Nouveau alatt a legalacsonyabb órajelen indul. A `fusion-admin gpu pstate` a
`/sys/kernel/debug/dri/<n>/pstate` fájlt írja. A legfelső szint (a K1100M-en `0f`: 405–705 MHz mag, 2800 MHz
memória) a 0.0.84-ben tiltva volt, a 0.0.85 óta csak megerősítéssel állítható
(`gpu pstate set 0f lefagyhat`, a mérőprogramban `--pstate 0f --risky`). Indok: ezen a szinten a Nouveau a GDDR5
memória órajelét is átállítja, ami Keplernél nem mindig sikerül, és a kép megfagyhat. Túlmelegedés nem várható:
a 470 a mérés szerint végig ezen a memóriasebességen fut (nvidia-smi: 1400 MHz = 2800 effektív), 62 °C-on. A beállítás az újraindításig él. Ha a Secure Boot miatt a kernel lezárt
(lockdown), a debugfs nem érhető el; ezt a parancs kiírja.

## Ellenőrzés a ZBookon

A gép töltőn legyen (az akku-mérés kivétel), a Terminálban:

1. **470 (a szokásos indítás).**
   ```sh
   fusion-gpumeasure --check            # Profil: nvidia-kepler-470, Vulkan: Quadro K1100M, „Vulkan ICD: csak …nvidia_icd.json”
   fusion-gpumeasure                    # ~8 perc, a végén kézi kérdések
   ```
2. **Nouveau, alap órajel.** Újraindítás → indítómenü: „Fúzió — mérés: Nouveau (nyílt NVIDIA-driver)”.
   ```sh
   fusion-gpumeasure --check            # OpenGL: NVE7 / nouveau; Vulkan: NVK; órajel-szintek listája
   fusion-gpumeasure
   ```
3. **Nouveau, középső órajel** (ugyanabban az indításban):
   ```sh
   sudo -n /usr/lib/fusion/bin/fusion-admin gpu pstate list
   fusion-gpumeasure --pstate 0a        # a listában lévő középső szint
   ```
4. **Akku** (mindkét driverrel, töltő nélkül, 30 perc üresjárat):
   ```sh
   fusion-gpumeasure --no-bench --no-manual --battery 30
   ```

Az eredmények: a saját mappában, `~/gpumeasure-<profil>[-p<szint>]-<idő>.txt` (a `/data/fusion` a felhasználónak nem írható). Ezeket kell összevetni (vagy elküldeni).

## Eredmények a ZBookon (2026-12-15, 0.0.84)

| | 470 | Nouveau `07` | Nouveau `0a` |
|---|---|---|---|
| glmark2 (OpenGL) | 1727 | 492 (28%) | 1037 (60%) |
| vkmark (Vulkan) | 1718 | 245 (14%) | 442 (26%) |
| GPU-csúcshőfok | 62 °C | 54 °C | 63 °C |
| LightBurn, Firefox (4K is), ablakok, altatás | rendben | rendben | rendben |
| SolidCraft (henger palástja) | **szétesik** | hibátlan | hibátlan |

A SolidCraft rajzhibája a 470-hez kötődik (Nouveau alatt ugyanaz a modell hibátlan). Akku-mérés: István szerint nem
releváns (töltőn használja). Következő: `--pstate 0f --risky` (0.0.85).

## Mit nézünk a döntéshez

- glmark2 / vkmark pontszám: a Nouveau `0a`-n a 470-hez képest (Kepleren a Nouveau várhatóan lassabb);
- a hőfok-csúcs a tesztek alatt;
- az akku: üresjáratban hány W;
- a kézi kérdések: LightBurn vászon, SolidCraft forgatás, Firefox-videó, ablakok, külső kijelző, **altatás–ébresztés**
  (a 470-nél ez gyenge pont volt: 0.0.55–0.0.56).

Ha a Nouveau `0a`-n a mindennapi munka (LightBurn, SolidCraft, videó) rendben van, és az altatás is megbízható,
akkor jöhet a következő lépés: a Nouveau mint alapértelmezett, a 470 tartalékként. Addig a 470 marad.

## Mi maradt ellenőrizetlen (a felhőben nem próbálható)

- A teljes build (a képméret: kb. +100 MB kicsomagolva; a slot 4096 MiB, a build ellenőrzi).
- A QEMU-önteszt (`FUSION-GPU: CHECK`).
- Minden, ami valódi NVIDIA-hardvert kér: a 470-es munkamenet ICD-rögzítése, az NVK a K1100M-en, a `gpu pstate`
  (a sorformátum a Nouveau forrása szerint: `07: core … MHz memory … MHz`, `AC DC *` jelzéssel).

A mérőprogram a felhőben Xvfb-n, szoftveres grafikán (llvmpipe, lavapipe) végigfutott: glmark2 224 pont, vkmark
288 pont (immediate). Az `xinitrc` ICD-része öt esetre ki van próbálva, a `hwprobe-test.sh` 40/40.

## Visszavonás

A 0.0.83-as `.fupd` visszatelepítése, vagy az indítómenüben az előző slot (A/B). Kódban: a fenti fájlok változása
egy commitban van.

## Döntés és 0.0.86 (2026-12-15)

A `0f` mérés (0.0.85): az órajel beállt (705 MHz / 2800 MHz), a glmark2 a vége felé járt, amikor az X leállt (a
kernel nem jelzett GPU-hibát; a részeredmény elveszett). A `0f` tehát nem stabil, a `0a` két teljes futásban az volt.

**István döntése:** a Nouveau `0a`-val legyen az alap, próbaüzemben; a 470 tartalék.

| Hol | Mi |
|---|---|
| `85-nvidia-nouveau.profile` | `priority = 9` (a 470-es 10 elé — minden NVIDIA kártyára), `session.vk_icd = nouveau_icd.json`, `gpu.pstate = below-top`, `requires_sole_adapter` mint a 470-nél |
| `fusion-gpu-clock` + `fusion-gpu-clock.service` | a bootkor (a hardverréteg után, a belépés előtt) a profil `gpu.pstate` szintje; ébredés után a `system-sleep/fusion` hívja újra; parancssor: `fusion.gpu.pstate=off\|<szint>` |
| `fusion-admin gpu pstate set below-top` | a legfelső alatti legmagasabb szint (a K1100M-en `0a`) |
| `boot/measure-entries` | „Fúzió — tartalék: NVIDIA 470 (zárt driver)” (`fusion.display.profile=nvidia-kepler-470`; F9: „Fuzio - NVIDIA 470 tartalek”) |
| `tests/hwprobe-test.sh` | 43 eset: az alap a Nouveau, a 470 a parancssorral; a 470-es modul- és Xorg-tesztek a felülírással |

Ha a Nouveau-val gond van: indítómenü → „tartalék: NVIDIA 470”. Visszavonás véglegesen: a profil `priority` értéke
vissza 85-re (vagy a 0.0.85-ös `.fupd`).

**Ellenőrzés a ZBookon (0.0.86):**
```sh
fusion-hwinfo                               # profil: nvidia-nouveau
sudo -n /usr/lib/fusion/bin/fusion-admin gpu pstate list     # a 0a mellett: AC DC *
journalctl -b -t fusion-gpu-clock           # „GPU-órajel: below-top → core 705 MHz memory 1600 MHz”
fusion-gpumeasure --check                   # Vulkan: csak az NVK
```
Altatás → ébresztés után a `pstate list` megint a `0a`-t mutatja. Utána egy hét mindennapi munka (LightBurn, lézer,
SolidCraft, Firefox, altatás), majd végleges döntés.
