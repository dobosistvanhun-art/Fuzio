# W15 — Hiányzó kernelmodulok (0.0.98)

**István (2026-12-16, 0.0.96):** „Hőfokokkal valami nem stimmel. Pasztázva is volt a gép kb. 3 hónapja. Ez nem vesz le a
teljesítményből is?” — a Hardver oldalon az `acpitz` temp3 / temp4 85 °C, az irányítópulton a Hőfok „–”, és
**processzor-hőmérő (`coretemp`) nincs a listában**.

## Ok
A 0.0.89 (7.0-s HWE-kernel) óta a képbe csak egy alaplista (`build/config/kernel-base-modules.list`) és az
`EXTRA_MODULES` kerül. Az alaplista a 6.8-as **linux-modules** csomag moduljaiból készült — de a 6.8-ban sok
laptop-modul a **linux-modules-extra** csomagban volt, és ezek kimaradtak: `coretemp`, `x86_pkg_temp_thermal`,
`intel_powerclamp`, `intel_rapl_msr`, `intel_pch_thermal`, `intel_cstate`, `rtsx_pci` + `rtsx_pci_sdmmc`,
`sdhci-pci`, `mmc_block` (SD-kártyaolvasó), `mei_me`, `i2c-i801`, `lpc_ich`, `hp_accel`, `hp-wmi-sensors`,
`r8169`, `intel-lpss-pci`, `k10temp` (AMD) …

## Javítás
`build/config/build.conf` → `KERNEL_MODULE_DIRS`: ezek alól a kernelmappák alól minden modul a képbe kerül (a
függőségeikkel) — általános hardvertámogatás, nincs „ha ZBook” logika: `drivers/hwmon`, `drivers/thermal`,
`drivers/powercap`, `drivers/platform/x86`, `drivers/mmc`, `drivers/misc`, `drivers/i2c/busses`, `drivers/mfd`,
`arch/x86/events`, `drivers/input`, `drivers/hid`, `drivers/net/ethernet`. A `drivers/watchdog` szándékosan
kimaradt (az Ubuntu kernelcsomagja tiltólistát ad hozzájuk, a képben nincs). A `pcspkr` / `evbug` a kmod
tiltólistáján van. A `build/steps/rootfs.sh` a mappák moduljait az alaplistához fűzi.

Szimulálva a 7.0-s modulfán (a `customize.sh` másoló ciklusával): **2339 modul, 58 MB** (előtte 1054 / 40 MB), 1,6 perc.

## A 85 °C és a teljesítmény
- A processzor túlmelegedés elleni védelme (Intel TCC / PROCHOT, lassítás kb. 100 °C-nál) a hardverben van, nem függ
  a hiányzó moduloktól — tehát a modulok hiánya nem lassított; a teljesítményt a valódi hőmérséklet döntené el.
- Az `acpitz` zónák a BIOS ACPI-zónái; HP-gépeken egyes zónák állandó (nem mért) értéket adnak. A coretemp-pel a
  valódi mag- és csomaghőmérséklet látszik majd — azzal dönthető el, melegszik-e a gép.

## Ellenőrzés a ZBookon
```sh
cat /sys/class/hwmon/hwmon*/name           # benne kell lennie: coretemp (Beállítások → Hardver → Hőmérséklet is)
for z in /sys/class/thermal/thermal_zone*; do echo "$(cat $z/type) $(cat $z/temp)"; done   # kétszer, terhelés alatt is
grep MHz /proc/cpuinfo                    # a magok órajele (terhelés alatt ~3 GHz körül kell lennie)
lsmod | grep -E 'coretemp|rtsx|sdhci'
```

## Build: újrapróbálás az Ubuntu-tükrök 404-ei ellen
A ZBookon a build előbb a `security.ubuntu.com`-on, majd az `archive.ubuntu.com`-on is 404-et kapott a python3.12
…0.19 csomagjaira: a tükrök mögötti szerverek egy része órákig régi volt (ugyanaz a kérés máshol 200). Javítás:
`build/lib/common.sh` — minden `mmdebstrap` hívás `Acquire::Retries "5"`-tel fut, és ha a letöltés így is elakad
(„Failed to fetch”), az egész lépés legfeljebb háromszor indul újra (30 mp szünettel; más hiba nem ismétlődik).
Kipróbálva: a felhőben a Core-build közben ugyanez a 404 jött négy csomagra — a második teljes futás megoldotta;
a háromszoros futás egy hamis mmdebstrap-pal.

A ZBookon ez kevés volt: **az apt a 404-et nem próbálja újra**, csomagonként kb. 25 % 404 mellett a három teljes futás
is elbukhat. Ezért `build/lib/apt-retry-proxy.py`: helyi, újrapróbáló HTTP-proxy (127.0.0.1, véletlen port), az apt
ezen át tölt (`Acquire::http::Proxy`, `Pipeline-Depth 0`); a csomagfájl (`/pool/`) 404-ét és minden 5xx-et / kapcsolati
hibát új kapcsolattal (= másik szerver) legfeljebb 12-szer kéri; a nagy csomagokat folyamatosan adja tovább. A
forráslista változatlan, a proxy beállítása (`/etc/apt/apt.conf.d/99mmdebstrap`) a végén kikerül a célrendszerből;
a futás végén egy sor: „apt-retry-proxy: N kérés, M újrapróbálás”. Kipróbálva: hamis tükörrel (2× 404 → 200), valódi
mmdebstrap-pal (minbase: 83 kérés), a teljes Core-build.

## Visszavonás
A `KERNEL_MODULE_DIRS` sor kiürítése a build.conf-ban.
