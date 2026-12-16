#!/usr/bin/env python3
"""Fusion Core — Devices modul teszt (0.0.96, C++): hamis szerepmappa és hamis /dev/fusion, a fusiond-cpp egy saját
munkamenet-buszon. Ellenőrzi: az indulási állapot; a /dev/fusion létrejötte (eddig nem volt), egy eszköz
csatlakozása és lecsatolása, egy új .role fájl — mind jelzésből (PropertiesChanged), lekérdezés nélkül.
(A Media a valódi /proc/self/mounts-ból jön: rootként a teszt egy tmpfs-t csatol; root nélkül ez a rész kimarad.)

    python3 tests/fusion-core-devices-test.py --cpp <fusiond-cpp>
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  OK    {name}")
    else:
        fail += 1
        print(f"  HIBA  {name} {extra}")


def bus(tmp):
    conf = os.path.join(tmp, "session.conf")
    with open(conf, "w") as f:
        f.write(f"""<busconfig><type>session</type><listen>unix:path={tmp}/session</listen>
<policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy>
</busconfig>""")
    p = subprocess.Popen(["dbus-daemon", f"--config-file={conf}", "--nofork", "--print-address"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return p, p.stdout.readline().strip()


def spin(cond, timeout=3.0):
    ctx = GLib.MainContext.default()
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        while ctx.pending():
            ctx.iteration(False)
        if cond():
            return True
        time.sleep(0.01)
    return cond()


def main():
    cpp = sys.argv[sys.argv.index("--cpp") + 1]
    tmp = tempfile.mkdtemp()
    sesb, addr = bus(tmp)
    roles, dev, devroot = os.path.join(tmp, "roles"), os.path.join(tmp, "dev/fusion"), os.path.join(tmp, "dev")
    os.makedirs(roles)
    os.makedirs(devroot)
    open(os.path.join(roles, "10-laser.role"), "w").write("# lézer\nrole = laser\nname = Lézervágó\nmatch.usb = 1a86:7523\n")
    open(os.path.join(roles, "20-printer.role"), "w").write("role = printer\nname = 3D nyomtató\n")
    open(os.path.join(devroot, "ttyUSB0"), "w").close()
    cdir = os.path.join(tmp, "core")
    shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
    shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
    print("Fusion Core — Devices (hamis szerepek és /dev/fusion)")
    conn = Gio.DBusConnection.new_for_address_sync(
        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=addr, FUSION_DEVICES_ROLES=roles, FUSION_DEV=dev,
               FUSION_MEDIA_DIR=os.path.join(tmp, "media"), FUSION_CORE_SYSFS=os.path.join(tmp, "sys"))
    p = subprocess.Popen([os.path.join(cdir, "fusiond-cpp")], env=env)
    changes = []
    conn.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                          "/org/fusionos/Core/Devices", None, 0, lambda *a: changes.append(a[5].unpack()[1]))

    def get_all():
        try:
            return conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Devices", "org.freedesktop.DBus.Properties",
                                  "GetAll", GLib.Variant("(s)", ("org.fusionos.Core.Devices",)),
                                  GLib.VariantType("(a{sv})"), 0, 2000, None).unpack()[0]
        except GLib.Error:
            return {}

    def roles_now():
        return [tuple(r) for r in get_all().get("Roles", [])]

    def changed_to(pred):
        return any("Roles" in c and pred([tuple(r) for r in c["Roles"]]) for c in changes)
    try:
        spin(lambda: bool(get_all()), 5)
        mods = conn.call_sync("org.fusionos.Core", "/org/fusionos/Core", "org.freedesktop.DBus.Properties", "Get",
                              GLib.Variant("(ss)", ("org.fusionos.Core", "Modules")), GLib.VariantType("(v)"), 0, 2000,
                              None).unpack()[0]
        check("a Modules listában a Devices", "Devices" in mods, mods)
        # 0.0.99: a GetAll a{sv}-je egyszeres variáns legyen — 0.0.94–0.0.98 között kettős volt (<<true>>), a Fusion.Core
        # QML-modul ezt nem bontotta ki, és az irányítópult „nincs akku / Hőfok —” állapotot mutatott
        nested = []
        for path, iface in (("/org/fusionos/Core/Power", "org.fusionos.Core.Power"),
                            ("/org/fusionos/Core/Devices", "org.fusionos.Core.Devices"),
                            ("/org/fusionos/Core/Hardware", "org.fusionos.Core.Hardware")):
            raw = conn.call_sync("org.fusionos.Core", path, "org.freedesktop.DBus.Properties", "GetAll",
                                 GLib.Variant("(s)", (iface,)), GLib.VariantType("(a{sv})"), 0, 2000, None).get_child_value(0)
            for i in range(raw.n_children()):
                e = raw.get_child_value(i)
                if e.get_child_value(1).get_variant().get_type_string() == "v":
                    nested.append(e.get_child_value(0).get_string())
        check("GetAll: egyszeres variánsok (nincs <<…>>)", not nested, nested)
        check("indulás: két szerep, egyik sincs csatlakoztatva (nincs /dev/fusion)",
              roles_now() == [("laser", "Lézervágó", False, ""), ("printer", "3D nyomtató", False, "")], roles_now())
        check("Media: üres lista, a(ss)", get_all().get("Media") == [], get_all().get("Media"))
        changes.clear()
        os.makedirs(dev)                                           # a udev létrehozza a /dev/fusion-t…
        os.symlink("../ttyUSB0", os.path.join(dev, "laser"))       # …és benne a szerep linkjét
        check("csatlakozás (a /dev/fusion most jön létre) → laser jelen, ttyUSB0 (jelzésből)",
              spin(lambda: changed_to(lambda r: r[0] == ("laser", "Lézervágó", True, "ttyUSB0"))), changes)
        changes.clear()
        os.unlink(os.path.join(dev, "laser"))
        check("lecsatolás → laser nincs jelen (jelzésből)",
              spin(lambda: changed_to(lambda r: r[0][2] is False)), changes)
        changes.clear()
        open(os.path.join(roles, "30-cnc.role"), "w").write("role = cnc\nname = CNC maró\n")
        check("új .role fájl → harmadik szerep (jelzésből)",
              spin(lambda: changed_to(lambda r: len(r) == 3 and r[2][0] == "cnc")), changes)
        # meghajtó csatolása (csak rootként; a build-gépen és a felhőgépen az, a ZBookon a felhasználó nem)
        usb = os.path.join(tmp, "media", "PENDRIVE")
        os.makedirs(usb)
        changes.clear()
        if os.geteuid() == 0 and subprocess.call(["mount", "-t", "tmpfs", "none", usb], stderr=subprocess.DEVNULL) == 0:
            check("meghajtó csatolva → Media: PENDRIVE (a csatolások jelzéséből)",
                  spin(lambda: any(c.get("Media") == [("PENDRIVE", usb)] for c in changes)), changes)
            changes.clear()
            subprocess.call(["umount", usb])
            check("leválasztva → Media üres", spin(lambda: any(c.get("Media") == [] for c in changes)), changes)
        else:
            print("  KIHAGYVA  meghajtó-csatolás (nem root / nem lehet csatolni)")
        changes.clear()
        os.utime(os.path.join(roles, "10-laser.role"))
        spin(lambda: False, 0.5)
        check("változatlan állapot → nincs fölösleges jelzés", not changes, changes)
    finally:
        p.terminate()
        p.wait(5)
        sesb.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Eredmény: {ok} sikeres, {fail} hibás")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
