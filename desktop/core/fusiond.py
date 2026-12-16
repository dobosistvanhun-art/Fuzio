#!/usr/bin/env python3
"""fusiond — a Fusion Core munkamenet-szolgáltatása, Python-megvalósítás (A) — 0.0.93, első modulok: Power, Hardware.

A szerződés: desktop/core/dbus/org.fusionos.Core.xml, docs/api/core.md. Munkamenet-busz, név: org.fusionos.Core.
Qt nélkül (GLib / Gio, a képben a python3-gi): a szolgáltatás kicsi maradjon, és a C++-változattal (B) tisztán
összemérhető legyen.

Események lekérdezés helyett:
  - Power: a kernel uevent-jelzései (netlink, NETLINK_KOBJECT_UEVENT) — a töltő be- / kihúzása, a töltöttség
    változása; mellé 60 mp-enként újraolvasás (a becsült idő miatt, és mert nem minden akku küld jelzést).
  - Hardware: a hőmérőkhöz nincs jelzés — 5 mp-enként a fő hőmérők (processzor-csomag, GPU), 30 mp-enként mind;
    csak akkor jelez, ha 1 °C-ot változott (0.0.94).

    fusiond.py              futtatás (a munkamenet indítja: fusiond)
    fusiond.py --selftest   saját buszon: indul, válaszol, a tulajdonságok olvashatók
"""
import json
import math
import os
import socket
import sys

import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))         # a forrásfából
sys.path.insert(0, "/usr/lib/fusion/desktop/lib")                       # a rendszerképben
from fusion import hwinfo, power  # noqa: E402

# a tesztekhez: hamis /sys (FUSION_CORE_SYSFS=/tmp/x/sys) — a C++-változat ugyanezt érti
SYSFS = os.environ.get("FUSION_CORE_SYSFS", "/sys")
power.PS_DIR = os.path.join(SYSFS, "class", "power_supply")

BUS_NAME = "org.fusionos.Core"
BASE = "/org/fusionos/Core"
API_VERSION = 1
POWER_POLL_S = 60
TEMP_POLL_S = 5            # a fő hőmérők (processzor-csomag, GPU)
TEMP_FULL_S = 30           # az összes hőmérő (Temperatures) — 0.0.94: ritkábban, mert minden olvasás ébreszt


def _xml():
    for p in (os.path.join(HERE, "dbus", "org.fusionos.Core.xml"), "/usr/lib/fusion/desktop/core/dbus/org.fusionos.Core.xml"):
        if os.path.exists(p):
            return Gio.DBusNodeInfo.new_for_xml(open(p).read())
    raise SystemExit("fusiond: hiányzik a szerződés (org.fusionos.Core.xml)")


def _version():
    for p in ("/etc/fusion-release", "/usr/lib/fusion/VERSION"):
        try:
            for line in open(p):
                if line.startswith("FUSION_VERSION="):
                    return line.split("=", 1)[1].strip().strip("'\"")
        except OSError:
            pass
    return "fejlesztői"


STATE = {"Charging": "charging", "Discharging": "discharging", "Full": "full", "Not charging": "not-charging"}


def read_power():
    bats = power.batteries()
    ac = power.ac_online()
    if not bats:
        return {"HasBattery": False, "OnAc": bool(ac), "Percent": -1, "State": "none", "Minutes": -1, "Health": -1,
                "Summary": ""}
    b = bats[0]
    return {"HasBattery": True, "OnAc": bool(ac), "Percent": b["percent"] if b["percent"] is not None else -1,
            "State": STATE.get(b["status"], "unknown"), "Minutes": b["minutes"] if b["minutes"] is not None else -1,
            "Health": b["health"] if b["health"] is not None else -1, "Summary": power.summary()}


CPU_CHIPS = ("coretemp", "k10temp", "zenpower")
GPU_CHIPS = ("nouveau", "amdgpu", "radeon", "i915", "xe")


class Sensors:
    """a hőmérők listája egyszer (név, címke — ezek nem változnak), utána csak a *_input fájlok olvasása.
    0.0.94 (ZBook-mérés: ~4 ébresztés / mp): minden sysfs-olvasás (a coretemp magonként a processzort is) ébreszt,
    ezért 5 mp-enként csak a fő hőmérők (a processzor-csomag — ha nincs, minden processzor-hőmérő —, és a GPU
    első hőmérője), a teljes lista 30 mp-enként."""

    def __init__(self):
        self.all = []                          # [(chip, label, path)]
        base = os.path.join(SYSFS, "class", "hwmon")
        try:
            mons = sorted(os.listdir(base))
        except OSError:
            mons = []
        for m in mons:
            d = os.path.join(base, m)
            chip = (hwinfo._read(os.path.join(d, "name")) or m)
            try:
                files = sorted(f for f in os.listdir(d) if f.startswith("temp") and f.endswith("_input"))
            except OSError:
                continue
            for f in files:
                n = f[:-6]
                self.all.append((chip, hwinfo._read(os.path.join(d, n + "_label")) or n, os.path.join(d, f)))
        cpu = [x for x in self.all if x[0] in CPU_CHIPS]
        pkg = [x for x in cpu if x[1].startswith(("Package", "Tdie", "Tctl"))]
        self.cpu = pkg or cpu
        self.gpu = [x for x in self.all if x[0] in GPU_CHIPS][:1]

    @staticmethod
    def _c(path):
        v = hwinfo._int(hwinfo._read(path), 0)
        return round(v / 1000, 1) if v > 0 else None

    def key(self):
        cpu = [c for c in (self._c(x[2]) for x in self.cpu) if c is not None]
        gpu = [c for c in (self._c(x[2]) for x in self.gpu) if c is not None]
        return {"CpuTemp": int(round(max(cpu))) if cpu else -1, "GpuTemp": int(round(max(gpu))) if gpu else -1}

    def full(self):
        out = []
        for chip, label, path in self.all:
            c = self._c(path)
            if c is not None:
                out.append((chip, label, float(c)))
        return out


SENSORS = None


def read_temps(full=True):
    global SENSORS
    if SENSORS is None:
        SENSORS = Sensors()
    r = SENSORS.key()
    if full:
        r["Temperatures"] = SENSORS.full()
    return r


SIG = {"Version": "s", "ApiVersion": "u", "Implementation": "s", "Modules": "as", "HasBattery": "b", "OnAc": "b",
       "Percent": "i", "State": "s", "Minutes": "i", "Health": "i", "Summary": "s", "CpuTemp": "i", "GpuTemp": "i",
       "Temperatures": "a(ssd)"}


class Core:
    def __init__(self, conn):
        self.conn = conn
        self.props = {
            "org.fusionos.Core": {"Version": _version(), "ApiVersion": API_VERSION, "Implementation": "python",
                                  "Modules": ["Hardware", "Power"]},
            "org.fusionos.Core.Power": read_power(),
            "org.fusionos.Core.Hardware": read_temps(),
        }
        self.paths = {"org.fusionos.Core": BASE, "org.fusionos.Core.Power": BASE + "/Power",
                      "org.fusionos.Core.Hardware": BASE + "/Hardware"}
        info = _xml()
        for iface in info.interfaces:
            if iface.name in self.paths:        # a Python-változat csak a Power és a Hardware modult szolgálja ki
                conn.register_object(self.paths[iface.name], iface, self._call, self._get, None)

    # --- D-Bus ---
    def _get(self, conn, sender, path, iface, prop):
        v = self.props.get(iface, {}).get(prop)
        return None if v is None else GLib.Variant(SIG[prop], v)

    def _call(self, conn, sender, path, iface, method, params, inv):
        if method == "Ping":
            inv.return_value(GLib.Variant("(s)", ("python",)))
        elif method == "Refresh":
            self.update_power()
            inv.return_value(None)
        elif method == "Inventory":
            try:
                inv.return_value(GLib.Variant("(s)", (json.dumps(hwinfo.inventory(), ensure_ascii=False),)))
            except Exception as e:                                 # a leltár hibája ne állítsa le a szolgáltatást
                inv.return_dbus_error("org.fusionos.Core.Error.Failed", str(e))
        else:
            inv.return_dbus_error("org.fusionos.Core.Error.NotSupported", method)

    def _set(self, iface, new):
        old = self.props[iface]
        changed = {k: v for k, v in new.items() if old.get(k) != v}
        if not changed:
            return
        old.update(changed)
        self.conn.emit_signal(None, self.paths[iface], "org.freedesktop.DBus.Properties", "PropertiesChanged",
                              GLib.Variant("(sa{sv}as)", (iface, {k: GLib.Variant(SIG[k], v) for k, v in changed.items()}, [])))

    # --- frissítés ---
    def update_power(self, *_):
        self._set("org.fusionos.Core.Power", read_power())
        return True

    def update_key_temps(self, *_):
        self._set("org.fusionos.Core.Hardware", read_temps(full=False))
        return True

    def update_temps(self, *_):
        new = read_temps()
        old = self.props["org.fusionos.Core.Hardware"]
        # a hőmérők listája csak akkor „változik”, ha valamelyik legalább 1 °C-ot mozdult (különben 5 mp-enként jelezne)
        if len(new["Temperatures"]) == len(old["Temperatures"]) and all(
                math.isclose(a[2], b[2], abs_tol=0.99) and a[:2] == b[:2]
                for a, b in zip(new["Temperatures"], old["Temperatures"])):
            new["Temperatures"] = old["Temperatures"]
        self._set("org.fusionos.Core.Hardware", new)
        return True


def uevent_socket(core):
    """a kernel eszközjelzései: power_supply → azonnali újraolvasás (a töltő, a töltöttség)"""
    try:
        s = socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, 15)        # NETLINK_KOBJECT_UEVENT
        s.bind((0, 1))
    except OSError as e:
        print(f"fusiond: nincs uevent-figyelés ({e}) — csak időzítve frissít", file=sys.stderr)
        return None
    s.setblocking(False)

    def on_data(fd, cond):
        try:
            while True:
                data = s.recv(16384)
                if b"SUBSYSTEM=power_supply" in data:
                    core.update_power()
        except BlockingIOError:
            pass
        return True
    GLib.io_add_watch(s.fileno(), GLib.PRIORITY_DEFAULT, GLib.IO_IN, on_data)
    return s


def run(bus_type=Gio.BusType.SESSION, address=None, ready=None):
    loop = GLib.MainLoop()
    conn = (Gio.DBusConnection.new_for_address_sync(address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
                                                    | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
            if address else Gio.bus_get_sync(bus_type, None))
    core = Core(conn)
    keep = uevent_socket(core)   # noqa: F841 — a foglalat éljen
    GLib.timeout_add_seconds(POWER_POLL_S, core.update_power)
    GLib.timeout_add_seconds(TEMP_POLL_S, core.update_key_temps)
    GLib.timeout_add_seconds(TEMP_FULL_S, core.update_temps)

    def acquired(*_):
        if ready:
            ready()

    def lost(*_):
        print("fusiond: az org.fusionos.Core nevet már más birtokolja — kilépés", file=sys.stderr)
        loop.quit()
    Gio.bus_own_name_on_connection(conn, BUS_NAME, Gio.BusNameOwnerFlags.DO_NOT_QUEUE, acquired, lost)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, loop.quit)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 2, loop.quit)
    loop.run()


if __name__ == "__main__":
    run()
