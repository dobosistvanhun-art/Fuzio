#!/usr/bin/env python3
"""Fusion Core szerződés-teszt (0.0.93): mindkét megvalósítás (Python, C++) ugyanazt válaszolja-e ugyanarra a hamis
gépre, és jelez-e változáskor (PropertiesChanged). Saját D-Bus-buszon fut (dbus-daemon), hálózat és root nélkül.

    python3 tests/fusion-core-test.py [--cpp <fusiond-cpp>]     (a C++ nélkül csak a Python-változat)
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


def wr(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text + "\n")


def fake_sysfs(base):
    for k, v in {"type": "Battery", "status": "Discharging", "capacity": "81", "energy_now": "40000000",
                 "energy_full": "50000000", "energy_full_design": "62500000", "power_now": "10000000"}.items():
        wr(os.path.join(base, "class/power_supply/BAT0", k), v)
    for k, v in {"type": "Mains", "online": "0"}.items():
        wr(os.path.join(base, "class/power_supply/AC", k), v)
    for k, v in {"name": "coretemp", "temp1_input": "47000", "temp1_label": "Package id 0", "temp2_input": "45000",
                 "temp2_label": "Core 0"}.items():
        wr(os.path.join(base, "class/hwmon/hwmon1", k), v)
    for k, v in {"name": "nouveau", "temp1_input": "52000"}.items():
        wr(os.path.join(base, "class/hwmon/hwmon3", k), v)


def get_all(conn, path, iface):
    r = conn.call_sync("org.fusionos.Core", path, "org.freedesktop.DBus.Properties", "GetAll",
                       GLib.Variant("(s)", (iface,)), GLib.VariantType("(a{sv})"), 0, 5000, None)
    return r.unpack()[0]


def wait_name(conn, timeout=10.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        r = conn.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner",
                           GLib.Variant("(s)", ("org.fusionos.Core",)), GLib.VariantType("(b)"), 0, 2000, None)
        if r.unpack()[0]:
            return time.monotonic() - t0
        time.sleep(0.02)
    return None


def run_impl(label, cmd, env, address):
    print(f"— {label}: {' '.join(cmd)}")
    conn = Gio.DBusConnection.new_for_address_sync(
        address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    p = subprocess.Popen(cmd, env=env)
    res = {}
    try:
        t = wait_name(conn)
        check(f"{label}: elindul, birtokolja a nevet", t is not None, "(nem jelent meg 10 mp alatt)")
        if t is None:
            return res
        res["start"] = t
        ping = conn.call_sync("org.fusionos.Core", "/org/fusionos/Core", "org.fusionos.Core", "Ping", None,
                              GLib.VariantType("(s)"), 0, 3000, None).unpack()[0]
        res["core"] = get_all(conn, "/org/fusionos/Core", "org.fusionos.Core")
        res["power"] = get_all(conn, "/org/fusionos/Core/Power", "org.fusionos.Core.Power")
        res["hw"] = get_all(conn, "/org/fusionos/Core/Hardware", "org.fusionos.Core.Hardware")
        check(f"{label}: Ping és Implementation", ping == res["core"]["Implementation"] and res["core"]["ApiVersion"] == 1
              and {"Hardware", "Power"} <= set(res["core"]["Modules"])
              and (label != "python" or list(res["core"]["Modules"]) == ["Hardware", "Power"]), (ping, res["core"]))
        pw = res["power"]
        check(f"{label}: Power (81 %, merül, 4 ó, 80 %)", pw["HasBattery"] and not pw["OnAc"] and pw["Percent"] == 81
              and pw["State"] == "discharging" and pw["Minutes"] == 240 and pw["Health"] == 80, pw)
        hw = res["hw"]
        check(f"{label}: Hardware (CPU 47 °C, GPU 52 °C, 3 hőmérő)", hw["CpuTemp"] == 47 and hw["GpuTemp"] == 52
              and len(hw["Temperatures"]) == 3, hw)
        intro = conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Power", "org.freedesktop.DBus.Introspectable",
                               "Introspect", None, GLib.VariantType("(s)"), 0, 3000, None).unpack()[0]
        check(f"{label}: Introspect (a szerződés felülete)", 'interface name="org.fusionos.Core.Power"' in intro
              and 'name="Refresh"' in intro)
        # ismeretlen metódus → szerződés szerinti hibanév
        try:
            conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Power", "org.fusionos.Core.Power", "Nincs", None,
                           None, 0, 3000, None)
            check(f"{label}: ismeretlen metódus hibát ad", False)
        except GLib.Error as e:
            check(f"{label}: ismeretlen metódus hibát ad", "NotSupported" in e.message or "UnknownMethod" in e.message, e.message)
        # változás: töltő be, 95 % → Refresh → PropertiesChanged
        got = []
        sid = conn.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                                    "/org/fusionos/Core/Power", None, 0,
                                    lambda *a: got.append(a[5].unpack()), )
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/AC/online"), "1")
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/BAT0/status"), "Charging")
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/BAT0/capacity"), "95")
        t0 = time.monotonic()
        conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Power", "org.fusionos.Core.Power", "Refresh", None,
                       None, 0, 3000, None)
        ctx = GLib.MainContext.default()
        while not got and time.monotonic() - t0 < 3:
            ctx.iteration(False)
            time.sleep(0.005)
        res["latency"] = time.monotonic() - t0
        conn.signal_unsubscribe(sid)
        ch = got[0][1] if got else {}
        check(f"{label}: PropertiesChanged a változáskor (csak a változottak)", got and got[0][0] == "org.fusionos.Core.Power"
              and ch.get("OnAc") is True and ch.get("Percent") == 95 and ch.get("State") == "charging"
              and "Health" not in ch, got)
        # vissza az alapra (a következő megvalósításhoz)
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/AC/online"), "0")
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/BAT0/status"), "Discharging")
        wr(os.path.join(env["FUSION_CORE_SYSFS"], "class/power_supply/BAT0/capacity"), "81")
        with open(f"/proc/{p.pid}/status") as f:
            res["rss"] = next(int(l.split()[1]) for l in f if l.startswith("VmRSS"))
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
        time.sleep(0.2)
    return res


def main():
    cpp = sys.argv[sys.argv.index("--cpp") + 1] if "--cpp" in sys.argv else None
    tmp = tempfile.mkdtemp()
    fake_sysfs(os.path.join(tmp, "sys"))
    conf = os.path.join(tmp, "bus.conf")
    with open(conf, "w") as f:
        f.write(f"""<busconfig><type>session</type><listen>unix:path={tmp}/bus</listen>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy>
</busconfig>""")
    bus = subprocess.Popen(["dbus-daemon", f"--config-file={conf}", "--nofork", "--print-address"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
    address = bus.stdout.readline().strip()
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address, FUSION_CORE_SYSFS=os.path.join(tmp, "sys"))
    print("Fusion Core szerződés-teszt")
    try:
        results = {"python": run_impl("python", [sys.executable, "-s", os.path.join(ROOT, "desktop/core/fusiond.py")],
                                      env, address)}
        if cpp:
            # a program mellé a szerződés (ahogy a rendszerképben: …/core/fusiond-cpp + …/core/dbus/)
            cdir = os.path.join(tmp, "core")
            shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
            shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
            results["cpp"] = run_impl("cpp", [os.path.join(cdir, "fusiond-cpp")], env, address)
            a, b = results["python"], results["cpp"]
            if a.get("power") and b.get("power"):
                same = {k: a["power"][k] == b["power"][k] for k in a["power"] if k != "Summary"}
                check("a két megvalósítás ugyanazt adja (Power)", all(same.values()), same)
                check("a két megvalósítás ugyanazt adja (Summary)", a["power"]["Summary"] == b["power"]["Summary"],
                      (a["power"]["Summary"], b["power"]["Summary"]))
                check("a két megvalósítás ugyanazt adja (Hardware)", a["hw"] == b["hw"], (a["hw"], b["hw"]))
        for k, r in results.items():
            if r.get("rss"):
                print(f"  {k:6}  indulás {r['start'] * 1000:.0f} ms · memória {r['rss'] / 1024:.1f} MB · "
                      f"változás → jelzés {r['latency'] * 1000:.1f} ms (ez a felhőgép, nem a ZBook)")
    finally:
        bus.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Eredmény: {ok} sikeres, {fail} hibás")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
