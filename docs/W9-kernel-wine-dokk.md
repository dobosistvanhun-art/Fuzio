# W9 — kernel 7.0, Wine 12.0-rc2, a dokk automatikus elrejtése (0.0.89)

**István (2026-12-16):** „itt a lehetőség a kernelt is lecserélni, és beépíteni a wine 12 rc kiadását is”; a 0.0.88-ról:
„teljes képernyőnél is fixen ott van a dokk, az ablak ennyivel kisebb”. Döntés a kérdésemre: **7.0, a 470 nélkül**
(a 470-es NVIDIA-driverhez az Ubuntu a 6.11-es HWE-kernel után nem ad modult; a 470.256.02 a 7.0-n nem fordul).

## Mi változott

| Hol | Mi |
|---|---|
| `build/config/build.conf` | `KERNEL_ABI=7.0.0-44-generic`, `KERNEL_PKG_VERSION=7.0.0-44.44~24.04.1` (noble-updates, `linux-signed-hwe-7.0` / `linux-hwe-7.0`; SHA256 a `FETCH_POOL`-ban); nincs `linux-modules-extra` (a 7.0-tól a `linux-modules` hozza mind a ~6900 modult); `NVIDIA_ENABLE="0"` (a 470-es beállítások megmaradtak, ha valaha vissza kellene hozni); `EXTRA_MODULES`: az új HDA-kodeknevek (a 6.17-től `snd-hda-codec-alc*`, `cs420x/cs421x/cs8409`, `intelhdmi`, `nvhdmi`); Wine `12.0-rc2` (`a2dbe4e6354dfa797077a08d9674ddd274530a98`) |
| `build/config/kernel-base-modules.list` (új) | a képbe kerülő alapmodulok: a 6.8-as Ubuntu-kernel alapcsomagjának modulnevei, abból a 7.0-ban is modulként létező 964 (a többi beépült: kriptó, `xhci-pci` stb., vagy külön csomag: zfs, v4l2loopback) |
| `rootfs/packages.list`, `rootfs/customize.sh` | a `linux-modules` nem apt-tal jön (az ~160 MB lenne), hanem a letöltött csomagból másolódik: alaplista + `EXTRA_MODULES` + függőségek, és a `modules.builtin*`, `modules.order`; az NVIDIA-rész csak `NVIDIA_ENABLE=1`-nél |
| `build/steps/fetch.sh`, `drivers.sh`, `rootfs.sh` | NVIDIA-letöltés, -fordítás és -csomagok csak `NVIDIA_ENABLE=1`-nél |
| `build/steps/build.sh` | az initramfs a kernelbe épített modult (pl. `xhci-pci` a 7.0-ban) átugorja |
| `hardware/profiles/10-nvidia-kepler-470.profile` → `tests/fixtures/profiles-470/` | a képben nincs 470-es profil; a hwprobe-tesztek (modulparaméter, újratöltés, Xorg-útvonal) a tesztkészletből használják; új teszt: a régi 470-es parancssor a képben a Nouveau-ra esik vissza |
| `rootfs/overlay/usr/lib/fusion/boot/measure-entries`, `fusion-update` | a „tartalék: NVIDIA 470” és a „mérés: KMS nélkül (nvidia-drm.modeset=0)” bejegyzés megszűnt; a frissítő a lemezről törli (`RETIRED_ENTRIES`). Javítás: a 0.0.86-ban a „Fuzio - NVIDIA 470 tartalek” UEFI-bejegyzés neve nem a „Fuzio meres - ” előtaggal kezdődött, ezért a frissítő nem ismerte fel, és **minden indításkor újat írt** — most a régi név is felismert, a fölöslegesek törlődnek |
| `desktop/lib/fusion/x11.py` | `setup_panel(…, reserve=False)`: dokk-típus foglalás nélkül |
| `desktop/lib/fusion/style.py`, `desktop/bin/fusion-style` | új kulcs: `dock` = `auto` (alap) / `fixed`; `fusion-style set dock auto|fixed` |
| `desktop/shell/fusion_shell.py` | a dokk „auto” módban nem foglal helyet; 200 ms-onként: elbújik, ha az aktuális asztal egy látható ablaka belelóg a dokk sávjába; előjön, ha az egér a képernyő aljához ér (és amíg rajta / mellette van), ha az indító / programtár / áttekintő nyitva van, vagy ha nincs ablak alatta |
| Beállítások → Asztal → Megjelenés | „Dokk”: Automatikusan elbújik / Mindig látszik |

## Kipróbálva (a felhőben, nem a ZBookon)
- A 7.0-s csomagok: a noble-updates indexében (verzió, SHA256), a modulcsomag letöltve és kibontva; a customize.sh
  modulmásoló része erre lefuttatva: 1054 modul, 40 MB (a régi kép nagyságrendje), a depmod után minden
  `EXTRA_MODULES` modul és az initramfs modulja (erofs, overlay, ahci, uas, usb-storage, usbhid, hid-generic) látható;
  az `iwlwifi` a 7.0-ban is az `iwlwifi-7260-17.ucode`-ot kéri (a ZBook Wi-Fi-je).
- Wine 12.0-rc2: a forrás a GitHub-tükörről, a commit egyezik; a két folt (`fwr/wine-patches/`) illeszkedik.
- Dokk (Xvfb + JWM + picom + Shell): ablak nélkül látszik; nagyított ablaknál a keret a képernyő aljáig ér, a dokk
  elbújik; az egér a képernyő alján → előjön; az egér el → újra elbújik; az ablak bezárása után újra látszik.
- `tests/hwprobe-test.sh` 44/44, `tests/fusion-api-test.py` 79/79, Beállítások önteszt (QML ok, SLOTS ok),
  a build-lépések szintaxisa (`bash -n`).

## Nem ellenőrzött
- **A teljes build** (fetch → rootfs → build) a 7.0-s kernellel és a **Wine 12.0-rc2 fordítása** (a felhőgépen 2 mag,
  ~2–3 óra lenne): ez a ZBookon a `fusion-dev rebuild`-del fut először. Ha a Wine fordítása elhasal, a build.conf-ban a
  Wine-sorok visszaírhatók a 11.0-ra.
- A ZBookon a 7.0-s kernel: Nouveau + NVK, a GPU-órajel (`fusion-gpu-clock`, debugfs `pstate`), altatás, hang (IDT
  kodek), Wi-Fi, Bluetooth, kamera, a lézer (CH340) és a nyomtató (CP2102) soros portja, LightBurn a Wine 12-vel.
- A QEMU-s build-teszt.

## Visszavonás
- Kernel: a build.conf 0.0.88-as kernelsorai (6.8.0-142 + modules-extra + SHA256-ok), `NVIDIA_ENABLE="1"`, a
  `linux-modules-@KERNEL_ABI@` sor a `packages.list`-be, a 470-es profil vissza a `hardware/profiles/` alá.
- A futó gépen: az A/B frissítés miatt a másik slotban a 0.0.88 marad (Beállítások → Rendszerfrissítés → visszaállítás).
- Dokk: Beállítások → Asztal → Dokk → Mindig látszik (`fusion-style set dock fixed`).

## 0.0.91 — az első ZBook-indítás a 7.0-val nem sikerült
- István (2026-12-16, fénykép): „Fúzió: a rendszer nem indítható. A rendszerkép partíciója nem található (FUSION_B).”
  — a 0.0.90 próba-indítása; három sikertelen próba után a 0.0.88 indul magától.
- A felhőben (QEMU, ugyanaz a 7.0-s kernel és modulkészlet, AHCI-vezérlő, GPT FUSION_A/B/DATA): az `ahci` és a
  `libahci` betöltődik, a lemez és mindhárom partíció látszik — a hiba ott nem jön elő. A 7.0-ban a `libata`,
  `scsi_mod`, `sd_mod`, `ata_piix`, `xhci-pci`, `ehci-pci` beépített; az `nvme` modul (de a ZBook a SATA-s ADATA
  SSD-ről indul).
- 0.0.91: az init a hiba helyén kiírja a hibakereséshez kellő adatokat (be nem töltött modulok, lemezek,
  partíciók, boot-lemez, a kernelnapló SATA-sorai), és Enterrel mentőhéj kérhető (`dmesg | less`). A következő
  lépés a ZBook képernyőjének fényképe ezzel a kiírással.
- A letöltő javítása: haladás 15 mp-enként, akadásnál újrapróbálás és folytatás (`curl -C -`).

## 0.0.92 — megvan az ok
- A 0.0.91 kiírása a ZBookon (fénykép): `modulok:` üres, `lemezek: nincs` — vagyis az initramfs egyetlen modult sem
  töltött be (nem a betöltés hibázott: a „nem töltődött be” sor sincs ott).
- Ok: `_resolve_modules` (`build/steps/build.sh`) a `set -euo pipefail` alatt: a `line=$(grep … | head -n1)` a nem
  talált modulnál (a 7.0-ban beépített `xhci-pci`) hibával tér vissza → a függvény kilép, mielőtt a beépített modult
  átugorná; mivel folyamat-behelyettesítésben futott (`done < <(…)`), a build nem állt meg, csak üres listát kapott.
  A felhős QEMU-próbám `pipefail` nélkül futott, ezért ott nem jött elő.
- Javítás: `|| true` a keresésnél; a feloldás külön lépésben, hibája és az üres lista `die`.
