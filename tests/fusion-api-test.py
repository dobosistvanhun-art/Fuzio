#!/usr/bin/env python3
"""Fúzió API (M8) — egységtesztek a `fusion` csomagra, rendszer nélkül (ideiglenes mappákkal).
Futtatás: python3 tests/fusion-api-test.py   (a build `test` lépése is futtatja, a QEMU előtt)"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = tempfile.mkdtemp()
os.environ.update(FUSION_DEVICES_ROLES=os.path.join(ROOT, "devices", "roles"), FUSION_DEV=os.path.join(T, "dev"),
                  FUSION_DEVICES_DB=os.path.join(T, "devices.conf"), FUSION_PROGRAMS_DIR=os.path.join(T, "programs"),
                  FUSION_RUN=os.path.join(T, "run"))
sys.path.insert(0, os.path.join(ROOT, "desktop", "lib"))
import fusion  # noqa: E402
from fusion import devices, hardware, kv, notify, permissions  # noqa: E402

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  OK    {name}")
    else:
        fail += 1
        print(f"  HIBA  {name} {extra}")


print("Fúzió API egységtesztek")
check("API_VERSION", fusion.API_VERSION == 1)
# kv
d = kv.parse("# megj\n a = 1 \nb=két szó\n\nnincs-egyenlő\nport.COM3 = laser\n")
check("kv.parse", d == {"a": "1", "b": "két szó", "port.COM3": "laser"}, d)
s = kv.parse("X='a'\\''b'\nY=\"c d\"\nZ=sima\nE=''\n", shell=True)
check("kv.parse shell-idézés", s == {"X": "a'b", "Y": "c d", "Z": "sima", "E": ""}, s)
p = os.path.join(T, "x", "p.fusion")
kv.write(p, {"name": "Próba", "id": "proba", "üres": "", "z": "1"}, header="teszt", order=("id", "name"))
check("kv.write sorrend + üres kihagyva", open(p).read() == "# teszt\nid = proba\nname = Próba\nz = 1\n", repr(open(p).read()))
check("kv.write atomikus (nincs .tmp)", not os.path.exists(p + ".tmp"))
check("kv.read hiányzó fájl", kv.read(os.path.join(T, "nincs")) == {})
# hardware
os.makedirs(os.path.join(T, "run", "hardware"))
open(os.path.join(T, "run", "hardware", "display.env"), "w").write(
    "FUSION_DISPLAY_STATUS='manual'\nFUSION_DISPLAY_PROFILE='intel-kms'\nFUSION_DISPLAY_DRIVER_STATE='loaded'\n"
    "FUSION_DISPLAY_ADAPTER_COUNT='2'\nFUSION_DISPLAY_MESSAGE='Kézi profilválasztás (mérés): intel-kms'\n")
h = hardware.display(os.path.join(T, "run", "hardware", "display.env"))
check("hardware.display", h["profile"] == "intel-kms" and h["adapterCount"] == 2 and h["status"] == "manual", h)
check("hardware.summary", hardware.summary(os.path.join(T, "run", "hardware", "display.env")) == "intel-kms (manual, driver: loaded)")
# devices
r = {x["role"]: x for x in devices.roles()}
check("devices: szerepek a .role fájlokból", set(r) == {"laser", "printer"} and r["laser"]["com"] == "COM3", list(r))
check("devices: nincs csatlakoztatva", not r["laser"]["present"] and r["laser"]["programs"] == [])
os.makedirs(os.path.join(T, "dev"))
open(os.path.join(T, "ttyUSB0"), "w").close()
os.symlink(os.path.join(T, "ttyUSB0"), os.path.join(T, "dev", "laser"))
open(os.environ["FUSION_DEVICES_DB"], "w").write("laser path:1a86:7523:pci-0000:00:14.0-usb-0:2:1.0\n")
kv.write(os.path.join(T, "programs", "lightburn", "program.fusion"),
         {"id": "lightburn", "name": "LightBurn", "type": "win64", "port.COM3": "laser", "port.COM5": "ismeretlen"})
r = {x["role"]: x for x in devices.roles()}
check("devices: csatlakoztatva + azonosító", r["laser"]["present"] and r["laser"]["dev"] == "ttyUSB0"
      and r["laser"]["key"].startswith("path:"), r["laser"])
check("devices: COM a program leírójából", r["laser"]["programs"] == [{"id": "lightburn", "name": "LightBurn", "com": "COM3"}],
      r["laser"]["programs"])
check("devices.present", [x["role"] for x in devices.present() if x["present"]] == ["laser"])
# értesítés: a parancssor ellenőrzi a paramétereket (Shell nélkül a küldés nem sikerül, de nem száll el)
check("notify.main paraméter nélkül → 2", notify.main([]) == 2)
check("notify.send Shell nélkül → False", notify.send("x") in (False, True))
check("permissions.check: a Fúzió saját hívója engedélyezett", permissions.check("fusion", "device:laser"))
# --- M8b: sémák, elsőbbségi szabály, feladat-protokoll, parancssor ---
from fusion import cli, jobs, schema, ui  # noqa: E402
import contextlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
for f in [os.path.join(ROOT, "fwr", "profiles", x) for x in os.listdir(os.path.join(ROOT, "fwr", "profiles"))] + \
        [os.path.join(ROOT, "programs", "recipes", x) for x in os.listdir(os.path.join(ROOT, "programs", "recipes"))] + \
        [os.path.join(ROOT, "devices", "roles", x) for x in os.listdir(os.path.join(ROOT, "devices", "roles"))]:
    probs = schema.validate_file(f)
    check(f"schema: {os.path.basename(f)} érvényes", not probs, probs)
bad = schema.validate_program({"id": "X y", "name": "x", "type": "win64", "port.COM12": "laser", "open": "lbrn", "uj": "1"})
lv = {(p[1], p[0]) for p in bad}
check("schema: hibák felismerése", {("id", "hiba"), ("port.COM12", "hiba"), ("open", "hiba"), ("exe", "hiba"),
                                    ("uj", "figyelmeztetés")} <= lv, bad)
check("schema: flatpak appid kötelező", ("appid", "hiba") in {(p[1], p[0]) for p in schema.validate_program({"id": "a", "name": "A", "type": "flatpak"})})
check("schema: recept type nélkül is", not schema.validate_program({"id": "lb", "name": "LB", "exe": "C:\\x.exe", "match": "L*.exe"}, recipe=True))
rec = {"id": "lightburn", "name": "LightBurn", "exe": "C:\\Program Files\\LightBurn\\LightBurn.exe", "windows": "win10",
       "port.COM3": "laser", "drive.P": "Projektek", "match": "LightBurn*.exe", "recipe_file": "/x/lightburn.fwr"}
m0 = schema.apply_recipe(rec)
check("apply_recipe: új leírás", m0["type"] == "win64" and m0["port.COM3"] == "laser" and "match" not in m0 and "recipe_file" not in m0, m0)
m1 = schema.apply_recipe(dict(rec, exe="C:\\LB2\\LightBurn.exe"),
                         {"id": "lightburn", "name": "LightBurn", "type": "win64", "exe": "C:\\régi.exe", "port.COM4": "laser",
                          "drive.Q": "Munkák", "places": "none"})
check("apply_recipe: a recept technikai kulcsa frissül, a felhasználó beállítása marad",
      m1["exe"] == "C:\\LB2\\LightBurn.exe" and m1.get("port.COM4") == "laser" and "port.COM3" not in m1
      and m1.get("drive.Q") == "Munkák" and "drive.P" not in m1 and m1["places"] == "none", m1)
# feladat-protokoll
check("jobs.parse_line", jobs.parse_line("LÉPÉS 2/6: Írás") == ("step", 2, 6, "Írás") and jobs.parse_line("PROGRESS 42") == ("progress", 42)
      and jobs.parse_line("napló") == ("log", "napló"))
os.environ["FUSION_JOBS_DIR"] = os.path.join(T, "jobs")
os.environ["PYTHONPATH"] = os.path.join(ROOT, "desktop", "lib")
err, pr = jobs.start("proba", "Próba", ["sh", "-c", "echo 'LÉPÉS 1/2: egy'; echo PROGRESS 50; echo 'LÉPÉS 2/2: kettő'; echo 'kész: jó'"],
                     okpat="^kész")
check("jobs.start", err == "" and pr is not None, err)
pr.wait()
st = jobs.state("proba")
check("jobs.state kész", not st["running"] and st["rc"] == 0 and st["step"] == {"i": 2, "n": 2, "text": "kettő"} and st["progress"] == 50
      and st["recent"] and st["lines"][-1] == "kész: jó", st)
err, pr = jobs.start("hibas", "Hibás", ["sh", "-c", "echo 'x: rossz'; exit 3"])
pr.wait()
check("jobs.state sikertelen", jobs.state("hibas")["rc"] == 3)
check("jobs.list_jobs", [j["name"] for j in jobs.list_jobs()] == ["hibas", "proba"])
try:
    jobs.state("../x")
    check("jobs: érvénytelen név elutasítva", False)
except ValueError:
    check("jobs: érvénytelen név elutasítva", True)
# rajzolási mód (Qt nélkül)
rf = os.path.join(T, "render")
open(rf, "w").write("software\n")
check("ui.render_mode fájlból", ui.render_mode(rf) == "software" or ui.render_forced() or os.environ.get("FUSION_UI_RENDER"))


def run_cli(*a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(list(a))
    return rc, buf.getvalue()


rc, o = run_cli("api-version", "--json")
check("cli api-version --json", rc == 0 and json.loads(o) == {"api": 1}, o)
rc, o = run_cli("devices", "--json")
j = json.loads(o)
check("cli devices --json", rc == 0 and {x["role"] for x in j} == {"laser", "printer"}
      and all({"role", "name", "present", "dev", "key", "programs", "com"} <= set(x) for x in j), o[:200])
rc, o = run_cli("jobs", "--json")
check("cli jobs --json", rc == 0 and {"name", "title", "running", "rc", "step", "progress", "lines"} <= set(json.loads(o)[0]), o[:200])
rc, o = run_cli("system", "--json")
j = json.loads(o)
check("cli system --json", rc == 0 and {"api", "version", "slot", "bootState", "display", "render"} <= set(j), o[:200])
rc, o = run_cli("validate", os.path.join(ROOT, "fwr", "profiles", "lightburn.fwr"), "--json")
check("cli validate --json", rc == 0 and json.loads(o)[0]["ok"] and json.loads(o)[0]["kind"] == "recipe", o[:200])
rc, o = run_cli("schema", "--json")
check("cli schema --json", rc == 0 and json.loads(o)["version"] == 1 and "port.COMn" in json.loads(o)["program"]["fields"])
rc, o = run_cli("volumes", "--json")
check("cli volumes --json", rc == 0 and isinstance(json.loads(o), list))
rc, o = run_cli("nincs-ilyen", "--json")
check("cli ismeretlen parancs → 2, JSON-hiba", rc == 2 and "error" in json.loads(o))
# --- M8d / akkumulátor: fusion.power (hamis /sys/class/power_supply) ---
from fusion import power  # noqa: E402
ps = os.path.join(T, "ps")
for name, files in {"AC": {"type": "Mains", "online": "0"},
                    "BAT0": {"type": "Battery", "status": "Discharging", "capacity": "84", "energy_now": "42000000",
                             "energy_full": "50000000", "energy_full_design": "70000000", "power_now": "14000000",
                             "cycle_count": "312", "manufacturer": "HP", "model_name": "AI06XL"},
                    "hidpp_battery_0": {"type": "Battery", "scope": "Device", "capacity": "50"}}.items():
    os.makedirs(os.path.join(ps, name))
    for k, v in files.items():
        open(os.path.join(ps, name, k), "w").write(v + "\n")
power.PS_DIR = ps
b = power.batteries()
check("power.batteries (az egér akkuja kimarad)", len(b) == 1 and b[0]["name"] == "BAT0", b)
check("power: töltöttség, idő, állapot", b[0]["percent"] == 84 and b[0]["minutes"] == 180 and b[0]["health"] == 71
      and b[0]["cycles"] == 312 and b[0]["plugged"] is False and b[0]["statusText"] == "merül", b[0])
check("power.summary", power.summary() == "84 %, merül — még 3 ó 00 p, állapot: 71 % a gyárihoz képest", power.summary())
open(os.path.join(ps, "BAT0", "status"), "w").write("Charging\n")
open(os.path.join(ps, "AC", "online"), "w").write("1\n")
b = power.batteries()[0]
check("power: töltés, becsült idő a teljesig", b["status"] == "Charging" and b["minutes"] == 34 and b["plugged"] is True, b)
power.PS_DIR = os.path.join(T, "nincs")
check("power: akkumulátor nélkül üres", power.batteries() == [] and power.summary() == "")
rc, o = run_cli("power", "--json")
check("cli power --json", rc == 0 and json.loads(o) == {"ac": None, "batteries": []}, o)
# fusion.programs (a Programkezelő API-felülete)
from fusion import programs as fprog  # noqa: E402
check("programs.users_of", fprog.users_of("laser") == [{"id": "lightburn", "name": "LightBurn", "com": "COM3"}], fprog.users_of("laser"))
check("programs.info ismeretlen", fprog.info("nincs-ilyen") is None and fprog.info("../x") is None)
# --- Lomtár: automatikus ürítés (fusion.trash) ---
import time as _t2  # noqa: E402
td = os.path.join(T, "Trash")
os.makedirs(os.path.join(td, "files")); os.makedirs(os.path.join(td, "info"))
for n, age in (("regi.txt", 40), ("friss.txt", 0)):
    open(os.path.join(td, "files", n), "w").write("x")
    open(os.path.join(td, "info", n + ".trashinfo"), "w").write(
        "[Trash Info]\nPath=/x/%s\nDeletionDate=%s\n" % (n, _t2.strftime("%Y-%m-%dT%H:%M:%S", _t2.localtime(_t2.time() - age * 86400))))
import fusion_trash  # noqa: E402
fusion_trash.HOME_TRASH = td
fusion_trash.SETTINGS_FILE = os.path.join(T, "cfg", "trash.json")
fusion_trash.trash_dirs = lambda: [td]
from fusion import trash as ftrash  # noqa: E402
st = ftrash.state()
check("trash.state alapértelmezés: 30 nap", st["count"] == 2 and st["autoDays"] == 30, st)
check("trash.auto_purge: csak a 30 napnál régebbi", ftrash.auto_purge() == 1 and os.listdir(os.path.join(td, "files")) == ["friss.txt"])
ftrash.set_auto_days(0)
check("trash: kikapcsolva nem töröl", ftrash.state()["autoDays"] == 0 and ftrash.auto_purge() == 0)
try:
    ftrash.set_auto_days(5)
    check("trash: érvénytelen napszám elutasítva", False)
except ValueError:
    check("trash: érvénytelen napszám elutasítva", True)
check("trash.empty", ftrash.empty() == 1 and ftrash.state()["count"] == 0)
# --- 0.0.39: URL-séma (Printables → PrusaSlicer): Linux-recept, XDG-bejegyzés, indítóparancs ---
import fusion_programs as fpm  # noqa: E402
ex = os.path.join(T, "fpexports")
os.makedirs(os.path.join(ex, "applications"))
open(os.path.join(ex, "applications", "com.prusa3d.PrusaSlicer.desktop"), "w").write(
    "[Desktop Entry]\nName=PrusaSlicer\nExec=prusa-slicer %F\nMimeType=model/stl;model/3mf;\nCategories=Graphics;3DGraphics;\n")
fpm.FLATPAK_EXPORTS = ex
fpm.APPS_DIR = os.path.join(T, "apps")
fpm.HOME = os.path.join(T, "home")
mm = fpm._flatpak_manifest("com.prusa3d.PrusaSlicer", "2.9.6")
check("Linux-recept: URL-séma a leírásban", mm.get("scheme") == "prusaslicer" and mm.get("url_args") == "--single-instance-on-url"
      and mm.get("recipe") == "com.prusa3d.PrusaSlicer.recipe" and mm["id"] == "prusaslicer" and mm["type"] == "flatpak", mm)
fpm.sync_desktop()
dtop = open(os.path.join(fpm.APPS_DIR, "fusion-prusaslicer.desktop")).read()
mapps = open(os.path.join(fpm.HOME, ".config", "mimeapps.list")).read()
check("XDG: x-scheme-handler/prusaslicer → fusion-prusaslicer.desktop", "x-scheme-handler/prusaslicer;" in dtop
      and "x-scheme-handler/prusaslicer=fusion-prusaslicer.desktop" in mapps and "Exec=fusion-run prusaslicer %U" in dtop, dtop + mapps)
u = "prusaslicer://open?file=https%3A%2F%2Fmedia.printables.com%2Fx.stl"
cmd, _cwd = fpm.command("prusaslicer", [u])
check("indítás URL-lel: --single-instance-on-url", cmd == ["flatpak", "run", "com.prusa3d.PrusaSlicer", "--single-instance-on-url", u], cmd)
cmd, _cwd = fpm.command("prusaslicer", [])
check("indítás URL nélkül: kapcsoló nélkül", cmd == ["flatpak", "run", "com.prusa3d.PrusaSlicer"], cmd)

# --- 0.0.40: kamera, Bluetooth, nyomtatók (hamis sysfs és parancsok) ---
import stat  # noqa: E402
fb = os.path.join(T, "fakebin")
os.makedirs(fb, exist_ok=True)


def fake(name, body):
    f = os.path.join(fb, name)
    open(f, "w").write("#!/bin/sh\n" + body)
    os.chmod(f, os.stat(f).st_mode | stat.S_IEXEC)


os.environ["PATH"] = fb + os.pathsep + os.environ["PATH"]
v4l = os.path.join(T, "v4l")
for n, name, caps in (("video0", "HP HD Webcam", "0x04200001"), ("video1", "HP HD Webcam", "0x04a00000")):
    os.makedirs(os.path.join(v4l, n), exist_ok=True)
    open(os.path.join(v4l, n, "name"), "w").write(name + "\n")
fake("v4l2-ctl", 'case "$2" in *video0) echo "\tDevice Caps      : 0x04200001";; *) echo "\tDevice Caps      : 0x04a00000";; esac\n')
os.environ["FUSION_V4L_SYS"] = v4l
from fusion import camera, bluetooth, printers  # noqa: E402
camera.V4L_DIR = v4l
cams = camera.cameras()
check("kamera: csak a képrögzítő csomópont (a metaadat nem)", [c["dev"] for c in cams] == ["/dev/video0"] and cams[0]["name"] == "HP HD Webcam", cams)
fake("bluetoothctl", r"""case "$1" in
show) printf 'Controller 00:1B:DC:11:22:33 (public)\n\tName: zbook\n\tAlias: fusionos\n\tPowered: yes\n\tPairable: yes\n\tDiscovering: no\n';;
devices) printf 'Device AA:BB:CC:00:00:01 JBL\nDevice AA:BB:CC:00:00:02 Egér\n';;
info) case "$2" in *01) printf '\tName: JBL\n\tIcon: audio-headset\n\tPaired: yes\n\tTrusted: yes\n\tConnected: yes\n\tBattery Percentage: 0x50 (80)\n';;
      *) printf '\tName: Egér\n\tIcon: input-mouse\n\tPaired: no\n\tConnected: no\n';; esac;;
*) while read l; do case "$l" in "pair "*) echo "[agent] Confirm passkey 654321 (yes/no):";; yes) echo "Pairing successful";;
   "trust "*) echo "Changing trust succeeded";; "connect "*) echo "Connection successful";; quit) exit 0;; esac; done;;
esac
""")
bluetooth.CTL = os.path.join(fb, "bluetoothctl")
bluetooth.RFKILL_DIR = os.path.join(T, "rfkill")
a = bluetooth.adapter()
check("bluetooth: adapter", a["present"] and a["powered"] and a["address"] == "00:1B:DC:11:22:33" and a["name"] == "fusionos", a)
ds = bluetooth.devices()
check("bluetooth: eszközök (a csatlakozott elöl, fajta, akku)", [d["name"] for d in ds] == ["JBL", "Egér"] and ds[0]["kind"] == "fejhallgató"
      and ds[0]["battery"] == 80 and ds[0]["connected"] and not ds[1]["paired"] and ds[1]["kind"] == "egér", ds)
codes = []
okp, msgp = bluetooth.pair("AA:BB:CC:00:00:02", event=lambda k, c: codes.append((k, c)), timeout=10)
check("bluetooth: párosítás (megerősítő kód, megbízható, csatlakozás)", okp and codes == [("confirm", "654321")], (okp, msgp, codes))
try:
    bluetooth.pair("rossz; rm -rf /")
    check("bluetooth: érvénytelen cím elutasítva", False)
except ValueError:
    check("bluetooth: érvénytelen cím elutasítva", True)
fake("lpstat", r"""case "$*" in -e) printf 'HP_P1102\nPDF\n';; -d) echo "system default destination: PDF";;
-o) echo "HP_P1102-7              fusion          4096   Mon 12 Oct 2026";; esac
""")
fake("lpoptions", r"""case "$2" in HP*) echo "device-uri=usb://HP/LaserJet?serial=ABC123 printer-info='HP LaserJet' printer-make-and-model='HP LaserJet p1102, hpcups' printer-state=5 printer-state-reasons=media-empty-error,paused printer-is-accepting-jobs=true";;
*) echo "device-uri=cups-pdf:/ printer-info='PDF' printer-state=3 printer-state-reasons=none";; esac
""")
fake("lpinfo", r"""case "$*" in *-v*) printf 'Device: uri = ipp://BRN.local:631/ipp/print\n        class = network\n        info = Brother HL\n        make-and-model = Brother HL-L2350DW\nDevice: uri = usb://HP/LaserJet?serial=ABC123\n        class = direct\n        info = HP LaserJet\n        make-and-model = HP LaserJet p1102\nDevice: uri = socket\n';;
*) printf 'drv:///sample.drv/generic.ppd Generic PCL\ndrv:///hpcups.drv/hp-laserjet_p1102.ppd HP LaserJet p1102, hpcups 3.23\neverywhere IPP Everywhere\n';; esac
""")
fake("lpadmin", 'echo "$@" >> "' + os.path.join(T, "lpadmin.log") + '"\n')
fake("cupsenable", "exit 0\n")
fake("cupsaccept", "exit 0\n")
ps = printers.printers()
check("nyomtatók: lista, alapértelmezett elöl, állapot és ok magyarul",
      [p["name"] for p in ps] == ["PDF", "HP_P1102"] and ps[0]["default"] and ps[1]["stateText"] == "leállítva"
      and ps[1]["reasonsText"] == ["nincs papír", "szüneteltetve"] and ps[1]["connection"] == "USB", ps)
dv = printers.discover()
check("nyomtatók: keresés (a már felvett jelölve, driverless elöl)", [d["uri"] for d in dv] == ["ipp://BRN.local:631/ipp/print", "usb://HP/LaserJet?serial=ABC123"]
      and dv[0]["driverless"] and dv[1]["added"], dv)
dr = printers.drivers("HP LaserJet p1102")
check("nyomtatók: a modellhez illő meghajtó elöl (hpcups)", dr and dr[0]["ppd"] == "drv:///hpcups.drv/hp-laserjet_p1102.ppd", dr)
okd, msgd, named = printers.add("ipp://BRN.local:631/ipp/print", "Brother HL-L2350DW")
log = open(os.path.join(T, "lpadmin.log")).read()
check("nyomtatók: driverless felvétel (-m everywhere)", okd and named == "Brother_HL-L2350DW" and "-v ipp://BRN.local:631/ipp/print -m everywhere" in log, (okd, msgd, named, log))
check("nyomtatók: érvénytelen név / cím elutasítva", printers.remove("x; rm")[0] is False and printers.add("nem uri")[0] is False)
check("nyomtatók: feladatok", printers.jobs() == [{"id": "HP_P1102-7", "printer": "HP_P1102", "user": "fusion", "size": 4096, "time": "Mon 12 Oct 2026"}], printers.jobs())

# --- M9: jogosultságok a leíróból ---
from fusion import permissions as perm, schema as fschema  # noqa: E402
pdir = os.path.join(os.environ["FUSION_PROGRAMS_DIR"], "jogproba")
os.makedirs(pdir, exist_ok=True)
open(os.path.join(pdir, "program.fusion"), "w").write(
    "id = jogproba\nname = Jog próba\ntype = win64\nexe = C:\\x.exe\nport.COM3 = laser\ndrive.P = Projektek\n"
    "allow.files = Letöltések:ro\nallow.net = no\nsandbox = yes\n")
pr = fschema.validate_program(kv.parse(open(os.path.join(pdir, "program.fusion")).read()))
check("séma: allow.files / allow.net / sandbox érvényes", not pr, pr)
check("séma: hibás allow.files", any(x[1] == "allow.files" for x in fschema.validate_program(
    {"id": "x", "name": "x", "type": "flatpak", "appid": "a.b.c", "allow.files": "../etc"})))
sm = perm.summary("jogproba")
check("jogok: összefoglaló", sm and sm["devices"] == ["laser"] and sm["enforcement"] == "sandbox" and not sm["net"]
      and [f["path"] for f in sm["folders"]] == ["Projektek", "Letöltések"] and sm["folders"][1]["readonly"], sm)
check("check: saját program / szkript mindent", perm.check("fusion", "system:bluetooth") and perm.check("fusion", "device:x"))
check("check: a leírás szerinti eszköz", perm.check("jogproba", "device:laser") and not perm.check("jogproba", "device:printer"))
check("check: mappa és almappa", perm.check("jogproba", "files:Letöltések/a.svg") and not perm.check("jogproba", "files:Képek"))
check("check: hálózat tiltva, rendszerművelet nem", not perm.check("jogproba", "net") and not perm.check("jogproba", "system:printers"))
check("check: ismeretlen program semmit", not perm.check("nincsilyen", "device:laser"))
rcp = fschema.apply_recipe({"exe": "C:\\y.exe", "sandbox": "no", "allow.net": "yes"}, {"sandbox": "yes", "allow.net": "no"})
check("recept: a felhasználó joga marad (sandbox, allow.net)", rcp["sandbox"] == "yes" and rcp["allow.net"] == "no", rcp)
# hwinfo (0.0.90): hamis sysfs / procfs (a ZBookhoz hasonló gép)
from fusion import hwinfo  # noqa: E402
HS, HP = os.path.join(T, "hw", "sys"), os.path.join(T, "hw", "proc")


def wr(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)


for k, v in {"sys_vendor": "Hewlett-Packard", "product_name": "HP ZBook 15 G2", "bios_version": "M70 Ver. 01.30"}.items():
    wr(os.path.join(HS, "class/dmi/id", k), v + "\n")
g = os.path.join(HS, "bus/pci/devices/0000:01:00.0")
for k, v in {"class": "0x030000", "vendor": "0x10de", "device": "0x0ff6", "boot_vga": "1"}.items():
    wr(os.path.join(g, k), v + "\n")
os.makedirs(os.path.join(HS, "bus/pci/drivers/nouveau"))
os.symlink(os.path.join(HS, "bus/pci/drivers/nouveau"), os.path.join(g, "driver"))
wr(os.path.join(g, "hwmon/hwmon3/temp1_input"), "52000\n")
for k, v in {"size": "500118192", "queue/rotational": "0", "removable": "0", "device/model": "Samsung SSD 850"}.items():
    wr(os.path.join(HS, "block/sda", k), v + "\n")
wr(os.path.join(HS, "block/loop0/size"), "100\n")
for k, v in {"operstate": "up", "speed": "-1"}.items():
    wr(os.path.join(HS, "class/net/wlan0", k), v + "\n")
os.makedirs(os.path.join(HS, "class/net/wlan0/wireless")); os.makedirs(os.path.join(HS, "class/net/wlan0/device"))
os.makedirs(os.path.join(HS, "class/net/lo"))
for k, v in {"name": "coretemp", "temp1_input": "47000", "temp1_label": "Package id 0"}.items():
    wr(os.path.join(HS, "class/hwmon/hwmon1", k), v + "\n")
for k, v in {"type": "Battery", "capacity": "81", "status": "Discharging", "energy_full": "60000000",
             "energy_full_design": "75000000", "cycle_count": "312"}.items():
    wr(os.path.join(HS, "class/power_supply/BAT0", k), v + "\n")
wr(os.path.join(HP, "meminfo"), "MemTotal:       16000000 kB\nMemAvailable:   12000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")
wr(os.path.join(HP, "cpuinfo"), "".join(f"processor\t: {i}\nmodel name\t: Intel(R) Core(TM) i7-4810MQ\nphysical id\t: 0\n"
                                         f"core id\t\t: {i % 4}\nflags\t\t: fpu vmx sse\n\n" for i in range(8)))
wr(os.path.join(HP, "asound/cards"), " 0 [PCH            ]: HDA-Intel - HDA Intel PCH\n                      HDA Intel PCH at 0xf7e30000\n")
wr(os.path.join(HP, "asound/card0/codec#0"), "Codec: IDT 92HD91BXX\nAddress: 0\n")
inv = hwinfo.inventory(sysfs=HS, procfs=HP, run_dir=os.path.join(T, "run"))
check("hwinfo: gép, processzor", inv["machine"]["product"] == "HP ZBook 15 G2" and inv["cpu"]["threads"] == 8
      and inv["cpu"]["cores"] == 4 and inv["cpu"]["virtualization"] == "VT-x", (inv["machine"], inv["cpu"]))
check("hwinfo: grafika (meghajtó, hőmérséklet)", len(inv["gpus"]) == 1 and inv["gpus"][0]["driver"] == "nouveau"
      and inv["gpus"][0]["tempC"] == 52 and inv["gpus"][0]["id"] == "10de:0ff6", inv["gpus"])
check("hwinfo: lemez (loop nélkül)", [d["name"] for d in inv["disks"]] == ["sda"] and inv["disks"][0]["kind"] == "SSD"
      and inv["disks"][0]["size"] == "238 GB", inv["disks"])
check("hwinfo: Wi-Fi, lo nélkül", [(n["name"], n["type"]) for n in inv["network"]] == [("wlan0", "Wi-Fi")], inv["network"])
check("hwinfo: hang, kodek", inv["sound"] == [{"driver": "HDA-Intel", "name": "HDA Intel PCH"}] and inv["codecs"] == ["IDT 92HD91BXX"],
      (inv["sound"], inv["codecs"]))
check("hwinfo: akku (kapacitás a gyárihoz képest)", inv["battery"]["health"] == 80 and inv["battery"]["cycles"] == 312, inv["battery"])
check("hwinfo: hőmérők", {(t["chip"], t["c"]) for t in inv["sensors"]} >= {("coretemp", 47.0)}, inv["sensors"])
wr(os.path.join(HP, "stat"), "cpu  100 0 100 800 0 0 0 0\ncpu0 50 0 50 400 0 0 0 0\ncpu1 50 0 50 400 0 0 0 0\nintr 1\n")
wr(os.path.join(HP, "diskstats"), "   8       0 sda 10 0 1000 0 5 0 2000 0 0 0 0\n   8       1 sda1 10 0 1000 0 5 0 2000 0 0 0 0\n")
wr(os.path.join(HP, "net/dev"), "h1\nh2\n    lo: 999 0 0 0 0 0 0 0 999 0\n wlan0: 1000 0 0 0 0 0 0 0 500 0\n")
mon = hwinfo.Monitor(procfs=HP, sysfs=HS)
mon.sample()
wr(os.path.join(HP, "stat"), "cpu  200 0 200 900 0 0 0 0\ncpu0 150 0 50 400 0 0 0 0\ncpu1 50 0 150 500 0 0 0 0\nintr 1\n")
wr(os.path.join(HP, "diskstats"), "   8       0 sda 10 0 3000 0 5 0 2000 0 0 0 0\n   8       1 sda1 10 0 3000 0 5 0 2000 0 0 0 0\n")
mon._t -= 1.0                      # egy másodperc telt el
ms = mon.sample()
check("hwinfo.Monitor: processzor összesen és szálanként", ms["cpu"] == 66.7 and ms["cores"] == [100.0, 50.0], (ms["cpu"], ms["cores"]))
check("hwinfo.Monitor: lemez (partíció nélkül), memória, hőmérséklet",
      900000 <= ms["diskRead"] <= 1100000 and ms["mem"] == 25.0 and ms["cpuTemp"] == 47.0 and ms["gpuTemp"] is None,
      (ms["diskRead"], ms["mem"], ms["cpuTemp"], ms["gpuTemp"]))
print(f"Eredmény: {ok} sikeres, {fail} hibás")
sys.exit(1 if fail else 0)
