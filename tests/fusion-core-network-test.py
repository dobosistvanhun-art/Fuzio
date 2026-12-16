#!/usr/bin/env python3
"""Fusion Core — Network modul teszt (0.0.95, C++): egy hamis iwd (net.connman.iwd) egy hamis rendszerbuszon, a
fusiond-cpp a munkamenet-buszon. Ellenőrzi: az indulási állapot, a jelerősség-ügynök (SignalLevelAgent), a kapcsolat
bontása / újra kapcsolódás és az iwd eltűnése jelzésből (PropertiesChanged) frissül — lekérdezés nélkül.

    python3 tests/fusion-core-network-test.py --cpp <fusiond-cpp>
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
ST = "/net/connman/iwd/0/3"
NET = ST + "/4f74686f6e_psk"


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  OK    {name}")
    else:
        fail += 1
        print(f"  HIBA  {name} {extra}")


IWD_XML = """<node>
<interface name="org.freedesktop.DBus.ObjectManager"><method name="GetManagedObjects">
  <arg type="a{oa{sa{sv}}}" direction="out"/></method>
  <signal name="InterfacesAdded"><arg type="o"/><arg type="a{sa{sv}}"/></signal>
  <signal name="InterfacesRemoved"><arg type="o"/><arg type="as"/></signal></interface>
<interface name="net.connman.iwd.Station">
  <method name="RegisterSignalLevelAgent"><arg type="o" direction="in"/><arg type="an" direction="in"/></method>
  <method name="GetOrderedNetworks"><arg type="a(on)" direction="out"/></method></interface>
</node>"""


def bus(tmp, name):
    conf = os.path.join(tmp, name + ".conf")
    with open(conf, "w") as f:
        f.write(f"""<busconfig><type>session</type><listen>unix:path={tmp}/{name}</listen>
<policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy>
</busconfig>""")
    p = subprocess.Popen(["dbus-daemon", f"--config-file={conf}", "--nofork", "--print-address"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return p, p.stdout.readline().strip()


def connect(address):
    return Gio.DBusConnection.new_for_address_sync(
        address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)


class FakeIwd:
    def __init__(self, conn):
        self.conn = conn
        self.state = "connected"
        self.agent = None                    # (küldő, út)
        self.objs_ids = []
        info = Gio.DBusNodeInfo.new_for_xml(IWD_XML)
        self.objs_ids.append(conn.register_object("/", info.lookup_interface("org.freedesktop.DBus.ObjectManager"),
                                                  self.call, None, None))
        self.objs_ids.append(conn.register_object(ST, info.lookup_interface("net.connman.iwd.Station"),
                                                  self.call, None, None))
        self.own = Gio.bus_own_name_on_connection(conn, "net.connman.iwd", 0, None, None)

    def managed(self):
        station = {"State": GLib.Variant("s", self.state), "Scanning": GLib.Variant("b", False)}
        if self.state == "connected":
            station["ConnectedNetwork"] = GLib.Variant("o", NET)
        return {
            ST: {"net.connman.iwd.Device": {"Name": GLib.Variant("s", "wlan0"), "Powered": GLib.Variant("b", True)},
                 "net.connman.iwd.Station": station},
            NET: {"net.connman.iwd.Network": {"Name": GLib.Variant("s", "Otthon"), "Type": GLib.Variant("s", "psk")}},
        }

    def call(self, conn, sender, path, iface, method, params, inv):
        if method == "GetManagedObjects":
            inv.return_value(GLib.Variant("(a{oa{sa{sv}}})", (self.managed(),)))
        elif method == "RegisterSignalLevelAgent":
            agent, thr = params.unpack()
            self.agent = (sender, agent, thr)
            inv.return_value(None)
            GLib.timeout_add(50, lambda: self.level(1) and False)        # 1. küszöb alatt → 3 oszlop
        elif method == "GetOrderedNetworks":
            inv.return_value(GLib.Variant("(a(on))", ([(NET, -6500)],)))
        else:
            inv.return_dbus_error("net.connman.iwd.NotSupported", method)

    def level(self, idx):
        if self.agent:
            self.conn.call(self.agent[0], self.agent[1], "net.connman.iwd.SignalLevelAgent", "Changed",
                           GLib.Variant("(oy)", (ST, idx)), None, 0, 3000, None, None, None)
        return True

    def set_state(self, state):
        self.state = state
        changed = {"State": GLib.Variant("s", state)}
        inval = [] if state == "connected" else ["ConnectedNetwork"]
        if state == "connected":
            changed["ConnectedNetwork"] = GLib.Variant("o", NET)
        self.conn.emit_signal(None, ST, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                              GLib.Variant("(sa{sv}as)", ("net.connman.iwd.Station", changed, inval)))

    def vanish(self):
        Gio.bus_unown_name(self.own)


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
    sysb, sys_addr = bus(tmp, "system")
    sesb, ses_addr = bus(tmp, "session")
    # hamis /sys: egy vezetékes csatoló (eth0, lekapcsolva), a Wi-Fi (wlan0)
    for n, files in {"eth0": {"operstate": "down"}, "wlan0": {"operstate": "up"}}.items():
        os.makedirs(os.path.join(tmp, "sys/class/net", n, "device"))
        for k, v in files.items():
            open(os.path.join(tmp, "sys/class/net", n, k), "w").write(v + "\n")
    os.makedirs(os.path.join(tmp, "sys/class/net/wlan0/wireless"))
    cdir = os.path.join(tmp, "core")
    shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
    shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
    print("Fusion Core — Network (hamis iwd)")
    sysc, sesc = connect(sys_addr), connect(ses_addr)
    iwd = FakeIwd(sysc)
    spin(lambda: False, 0.2)
    env = dict(os.environ, DBUS_SYSTEM_BUS_ADDRESS=sys_addr, DBUS_SESSION_BUS_ADDRESS=ses_addr,
               FUSION_CORE_SYSFS=os.path.join(tmp, "sys"))
    p = subprocess.Popen([os.path.join(cdir, "fusiond-cpp")], env=env)
    changes = []
    sesc.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                          "/org/fusionos/Core/Network", None, 0, lambda *a: changes.append(a[5].unpack()[1]))

    def get_all():
        try:
            return sesc.call_sync("org.fusionos.Core", "/org/fusionos/Core/Network", "org.freedesktop.DBus.Properties",
                                  "GetAll", GLib.Variant("(s)", ("org.fusionos.Core.Network",)),
                                  GLib.VariantType("(a{sv})"), 0, 2000, None).unpack()[0]
        except GLib.Error:
            return {}
    try:
        net = {}
        spin(lambda: (net.update(get_all()) or True) and net.get("SignalLevel") == 3, 5)
        check("indulás: iwd elérhető, kapcsolódva, Otthon, wlan0", net.get("Available") and net.get("WifiState") == "connected"
              and net.get("Ssid") == "Otthon" and net.get("WifiDevice") == "wlan0" and net.get("WifiPowered"), net)
        check("jelerősség-ügynök: regisztrálva a küszöbökkel, 3 oszlop", iwd.agent is not None
              and list(iwd.agent[2]) == [-60, -67, -74, -82] and net.get("SignalLevel") == 3, (iwd.agent, net.get("SignalLevel")))
        # (a cím a futtató gép valódi eth0-jáé lehet — a getifaddrs nem hamisítható; csak a név és az állapot számít)
        check("vezetékes csatoló a listában (eth0, down)", [tuple(x)[:2] for x in net.get("Wired", [])] == [("eth0", "down")],
              net.get("Wired"))
        changes.clear()
        iwd.level(0)
        check("erősebb jel → 4 oszlop (jelzésből)", spin(lambda: any(c.get("SignalLevel") == 4 for c in changes)), changes)
        changes.clear()
        iwd.set_state("disconnected")
        got = spin(lambda: any(c.get("WifiState") == "disconnected" for c in changes))
        merged = {k: v for c in changes for k, v in c.items()}
        check("kapcsolat bontása → disconnected, nincs SSID, nincs jel", got and merged.get("Ssid") == ""
              and merged.get("SignalLevel") == -1, merged)
        changes.clear()
        iwd.agent = None
        iwd.set_state("connected")
        got = spin(lambda: get_all().get("SignalLevel") == 3)
        check("újra kapcsolódás → az ügynök újra regisztrál, Otthon, 3 oszlop", got and get_all().get("Ssid") == "Otthon",
              get_all())
        changes.clear()
        iwd.vanish()
        check("az iwd eltűnik → Available=false, unavailable",
              spin(lambda: any(c.get("Available") is False for c in changes))
              and get_all().get("WifiState") == "unavailable", changes)
    finally:
        p.terminate()
        p.wait(5)
        sysb.terminate()
        sesb.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Eredmény: {ok} sikeres, {fail} hibás")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
