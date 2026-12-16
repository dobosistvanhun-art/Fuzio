# A `fusion` Python-csomag

| Modul | Mit ad |
| --- | --- |
| `fusion` | `API_VERSION`, útvonalak: `PREFIX`, `RUN`, `ADMIN`, `MEDIA` (`/run/media/fusion`), `CONFIG`; `add_paths()` |
| `fusion.kv` | `parse(szöveg, shell=False)`, `read(út)`, `write(út, adatok, header, order)` — atomikus |
| `fusion.schema` | `validate_program()`, `validate_role()`, `validate_file()`, `apply_recipe()`, `describe()` — [leirok.md](leirok.md) |
| `fusion.hardware` | `display()` (profil, állapot, driver, adapterek), `summary()` — csak olvas |
| `fusion.hwinfo` | `inventory(sysfs, procfs)` — a gép hardvere (mint a `fusion hwinfo --json`), `Monitor(procfs, sysfs).sample()` — terhelés két hívás különbségéből, `human(bájt)` — csak olvas, root nélkül (0.0.90) |
| `fusion.core` | a Fusion Core (fusiond) kezelése: `status()`, `use("python"|"cpp")`, `selftest()` — a szerződés: [core.md](core.md) (0.0.93) |
| `fusion.devices` | `roles()`, `present()`, `com_usage()`, `assign(szerep, eszköz)`, `forget(szerep)` (a `fusion-admin` kapun át) |
| `fusion.programs` | `list_programs()`, `info(id)`, `run(id, fájlok)`, `opener(fájl)`, `users_of(szerep)` — a Programkezelő felülete |
| `fusion.power` | `batteries()` (töltöttség, töltés / merülés, becsült idő, állapot a gyárihoz képest, ciklusok), `ac_online()`, `summary()` |
| `fusion.camera` | `cameras()` (csak a képrögzítő V4L2-csomópontok: név, USB-azonosító, meghajtó), `summary()` — csak olvas |
| `fusion.bluetooth` | `adapter()`, `devices()`, `power(be)`, `scan(mp)`, `pair(cím, esemény)`, `connect` / `disconnect` / `remove(cím)`, `rfkill()` — BlueZ |
| `fusion.printers` | `printers()`, `discover()`, `drivers(modell)`, `add(uri, modell)`, `add_pdf()`, `remove` / `set_default` / `enable` / `test_page(név)`, `jobs()`, `cancel(feladat)` — CUPS |
| `fusion.screen` | `off_minutes()`, `set_off_minutes(n)`, `off_now()`, `inhibitors()`, `query()` / `wanted()` / `commands()` / `apply()` — kijelző ki tétlenség után (DPMS), ébren tartás videó alatt |
| `fusion.trash` | `state()`, `set_auto_days(n)`, `auto_purge()`, `empty()` — Lomtár (freedesktop-szabvány), automatikus ürítés |
| `fusion.jobs` | `start()`, `state()`, `list_jobs()`, `parse_line()` — [feladatok.md](feladatok.md) |
| `fusion.notify` | `send(cím, szöveg, ikon, program, sürgősség, ms)` — `org.freedesktop.Notifications` |
| `fusion.ui` | `render_mode()`, `render_forced()`, `RENDER_FILE` — a felület rajzolása (Qt nélkül) |
| `fusion.x11` | `X11` — ablakok (EWMH); a Shell és a Feladatkezelő közös alapja; `setup_panel(xid, magasság, "top"|"bottom")`, `TOPBAR_HEIGHT`, `DOCK_HEIGHT` (0.0.87) |
| `fusion.style` | `load()`, `save(accent=, corners=, compositor=)`, `qml()`, `picom_conf()`, `jwm_style()`, `write_session()`, `ACCENTS`, `CORNERS` — a megjelenés (0.0.87); parancssor: `fusion-style` |
| `fusion.permissions` | `check(program, képesség)` a leírás szerint (a FusionOS saját hívója mindent; ismeretlen program semmit), `of(leírás)`, `summary(id)`, `caller()` — M9 |
| `fusion.cli` | a `fusion` parancs — [cli.md](cli.md) |

Egy hely, egy igazság:
- a COM-hozzárendelést a program leírója tartalmazza; a szerepfájl `windows.com` kulcsa csak javaslat;
- a kijelzőprofilt a `fusion-hwprobe` választja, az API csak olvassa;
- a rajzolási mód a `fusion.ui`-ban van.
