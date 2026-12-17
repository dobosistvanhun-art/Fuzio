#!/usr/bin/env python3
"""Fusion Core — Process modul teszt (0.0.101, C++): hamis /proc (stat, meminfo, loadavg, két folyamat); a fusiond-cpp
egy saját munkamenet-buszon. Ellenőrzi: feliratkozó nélkül nincs mérés (nincs időzítő); Subscribe után mér és jelez
(a processzor-% a /proc/stat különbségéből, memória, swap); a feliratkozó kapcsolatának bontásakor magától leiratkozik;
a Processes() listája (szülő, uid, állapot, RSS, processzor-% az előző hívás óta).

    python3 tests/fusion-core-process-test.py --cpp <fusiond-cpp>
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
CLK = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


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


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        f.write(text)
    os.rename(path + ".tmp", path)


def cpu_line(user, idle):
    return f"cpu  {user} 0 0 {idle} 0 0 0 0 0 0\ncpu0 {user} 0 0 {idle} 0 0 0 0 0 0\n"


def pstat(pid, name, state, ppid, utime, rss_pages):
    rest = [state, ppid, pid, pid, 0, -1, 0, 0, 0, 0, 0, utime, 0, 0, 0, 20, 0, 1, 0, 100, 1000, rss_pages]
    return f"{pid} ({name}) " + " ".join(str(x) for x in rest) + "\n"


def connect(addr):
    return Gio.DBusConnection.new_for_address_sync(
        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)


def main():
    cpp = sys.argv[sys.argv.index("--cpp") + 1]
    tmp = tempfile.mkdtemp()
    sesb, addr = bus(tmp)
    proc = os.path.join(tmp, "proc")
    write(os.path.join(proc, "stat"), cpu_line(1000, 9000))
    write(os.path.join(proc, "meminfo"), "MemTotal:       16000000 kB\nMemFree:         1000000 kB\n"
          "MemAvailable:   12000000 kB\nSwapTotal:       2000000 kB\nSwapFree:        1500000 kB\n")
    write(os.path.join(proc, "loadavg"), "0.39 0.50 0.60 2/345 12345\n")
    write(os.path.join(proc, "100", "stat"), pstat(100, "fusion-shell", "S", 1, 500, 2560))
    write(os.path.join(proc, "200", "stat"), pstat(200, "kworker (x)", "R", 2, 0, 0))
    os.makedirs(os.path.join(proc, "self"), exist_ok=True)
    cdir = os.path.join(tmp, "core")
    shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
    shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
    print("Fusion Core — Process (hamis /proc)")
    conn = connect(addr)
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=addr, FUSION_CORE_PROC=proc, FUSION_CORE_PROCESS_MS="200",
               FUSION_CORE_SYSFS=os.path.join(tmp, "sys"), FUSION_CORE_RUN=os.path.join(tmp, "run"),
               FUSION_CORE_UDEV=os.path.join(tmp, "udev"), FUSION_CORE_MOUNTS=os.path.join(tmp, "mounts"),
               FUSION_DEVICES_ROLES=os.path.join(tmp, "roles"), FUSION_DEV=os.path.join(tmp, "dev/fusion"))
    p = subprocess.Popen([os.path.join(cdir, "fusiond-cpp")], env=env)
    changes = []
    conn.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                          "/org/fusionos/Core/Process", None, 0, lambda *a: changes.append(a[5].unpack()[1]))

    def props():
        try:
            return conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Process", "org.freedesktop.DBus.Properties",
                                  "GetAll", GLib.Variant("(s)", ("org.fusionos.Core.Process",)),
                                  GLib.VariantType("(a{sv})"), 0, 2000, None).unpack()[0]
        except GLib.Error:
            return None

    def call(c, method, rtype=None):
        return c.call_sync("org.fusionos.Core", "/org/fusionos/Core/Process", "org.fusionos.Core.Process", method,
                           None, GLib.VariantType(rtype) if rtype else None, 0, 2000, None)
    try:
        spin(lambda: props() is not None, 5)
        g = props()
        check("indulás: memória, swap, terhelés, 2 folyamat, 0 feliratkozó",
              g["MemTotal"] == 16000000 * 1024 // 1048576 * 1048576 and g["MemUsed"] == 4000000 * 1024 // 1048576 * 1048576
              and g["SwapUsed"] == 500000 * 1024 // 1048576 * 1048576 and abs(g["Load1"] - 0.39) < 1e-9
              and g["ProcessCount"] == 2 and g["Subscribers"] == 0, g)
        changes.clear()
        write(os.path.join(proc, "stat"), cpu_line(1500, 9500))
        spin(lambda: False, 0.7)
        check("feliratkozó nélkül nincs mérés (nincs időzítő, nincs jelzés)", not changes, changes)
        sub = connect(addr)                             # egy másik program (pl. a Shell irányítópultja)
        call(sub, "Subscribe")
        check("Subscribe → mér: 1 feliratkozó (jelzésből)",
              spin(lambda: any(c.get("Subscribers") == 1 for c in changes)), changes)
        changes.clear()
        write(os.path.join(proc, "stat"), cpu_line(1500 + 75, 9500 + 25))   # 100 tick, ebből 25 tétlen → 75 %
        check("processzor 75 % (a /proc/stat különbségéből, jelzésből)",
              spin(lambda: any(c.get("CpuPercent") == 75 for c in changes)), changes)
        sub.close_sync(None)                            # a feliratkozó kilép
        check("a feliratkozó kilépett → magától leiratkozik (0 feliratkozó)",
              spin(lambda: any(c.get("Subscribers") == 0 for c in changes)), changes)
        changes.clear()
        write(os.path.join(proc, "stat"), cpu_line(3000, 9600))
        spin(lambda: False, 0.7)
        check("utána nincs mérés", not changes, changes)
        lst = call(conn, "Processes", "(a(uuussdt))").unpack()[0]
        by = {x[0]: x for x in lst}
        check("Processes(): pid, szülő, uid, név, állapot, RSS",
              by.get(100) and by[100][1] == 1 and by[100][2] == os.getuid() and by[100][3] == "fusion-shell"
              and by[100][4] == "S" and by[100][6] == 2560 * PAGE and by.get(200) and by[200][3] == "kworker (x)", lst)
        write(os.path.join(proc, "100", "stat"), pstat(100, "fusion-shell", "S", 1, 500 + CLK, 2560))
        time.sleep(0.5)
        lst = call(conn, "Processes", "(a(uuussdt))").unpack()[0]
        cpu = {x[0]: x[5] for x in lst}
        check("második hívás: a processzor-% az előző óta (1 mp munka ~0,5 mp alatt → >100 %)",
              cpu.get(100, 0) > 100 and cpu.get(200) == 0, cpu)
        call(conn, "Unsubscribe")                       # nem feliratkozott hívó: nem hiba
        check("Unsubscribe feliratkozás nélkül: rendben", props()["Subscribers"] == 0)
    finally:
        p.terminate()
        p.wait(5)
        sesb.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Eredmény: {ok} sikeres, {fail} hibás")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
