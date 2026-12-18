# W19 — Próba: Nouveau boost (0.0.102)

**István (2026-12-18):** „nekem kell a teljesítmény — a videokártyát kellene kicsit feljebb piszkálni”; a `0f` szint
(`fusion-gpumeasure --pstate 0f --risky`) a 7.0-s kernellel is lefagyott; kérdés: köztes érték? (Reddit-link a 2015-ös
nouveau GDDR5-ágról.)

## Helyzet
- A ZBook Quadro K1100M-jének VBIOS-szintjei (`fusion-admin gpu pstate list`): `07` (mag 405, memória 810 MHz),
  `0a` (mag 405–705, memória 1600 MHz — a Fúzió alapja 0.0.86 óta), `0f` (mag 405–705, memória 2800 MHz).
- A `0a` és a `0f` között csak a memória órajele más; a magórajel már a `0a`-n a base maximumán (705 MHz) van.
- Köztes szint nincs: a nouveau csak a VBIOS szintjei közül választ; más érték egy átírt nouveau-modult kérne
  kernelenként, bizonytalan haszonnal (a fagyás a GDDR5 átórajelezésében van, egy köztes érték ugyanazt futtatná).
- A Reddit-szál a 2015-ös kísérleti ág (Karol Herbst, GDDR5 PLL-javítás); ez a Linux 4.4 óta a kernelben van, a
  ZBookon a fagyás ennek ellenére jön (a levelezés szerint a fagyást alulfeszültség is okozhatja — máig nyitott).

## Mi készült
`rootfs/overlay/usr/lib/fusion/boot/measure-entries`: új bejegyzés a boot menüben — „Fúzió — próba: Nouveau boost
(magasabb GPU-órajel)”, a parancssorhoz: `nouveau.config=NvBoost=2`. A nouveau alapból a base-órajelnél megáll
(NvBoost=0); a 2 a VBIOS boost-táblázatának maximumáig engedi a **magórajelet**. A memória-órajel nem változik.
A bejegyzést a build az ESP-re teszi, a `fusion-update` a lemezen is pótolja (mint a többi mérési bejegyzést).
A nouveau-t a Hardware Layer a kmod `modprobe`-jával tölti be, így a parancssori paramétert megkapja.

## Kipróbálva (a felhőben)
- A bejegyzések fájlja a build ciklusával olvasva: 6 bejegyzés, az új is (`[fusion-proba-nouveau-boost] …
  [nouveau.config=NvBoost=2]`), az azonosító a frissítő mintájának megfelel.

## Nem ellenőrzött (a ZBookon kell)
- Van-e a K1100M VBIOS-ában boost-szint (ha nincs, a próba ugyanazt adja, mint a normál indítás).
- Stabil-e: `fusion-gpumeasure --pstate 0a` a próba-bejegyzéssel, és valódi munka (SolidCraft).

## Ellenőrzés
```sh
cat /proc/cmdline | tr ' ' '\n' | grep NvBoost          # nouveau.config=NvBoost=2
sudo -n /usr/lib/fusion/bin/fusion-admin gpu pstate list  # az „AC:” sor magórajele 705 MHz fölött?
fusion-gpumeasure --pstate 0a                             # összevetés a normál indítás mérésével
```

## Visszavonás
A normál „Fúzió” bejegyzéssel indítani (az az alapértelmezett); a bejegyzés sora törölhető a measure-entries-ből.
