"""a Fusion Core (fusiond) kezelése (0.0.93): állapot, a megvalósítás választása (python / cpp), önteszt.
A szerződés: docs/api/core.md, desktop/core/dbus/org.fusionos.Core.xml. A mérés: fusion-core-bench.

    status()          {"running", "implementation", "version", "api", "modules", "pingMs", "selected", "cppAvailable"}
    use(impl)         "cpp" (alap, 0.0.94) / "python" → ~/.config/fusion/core-impl, és a szolgáltatás újraindul
    volumes()         a kötetek a Storage modulból (0.0.97), vagy None
    processes()       a folyamatok a Process modulból (0.0.101), vagy None
    selftest()        mindkét megvalósítás saját buszon + a Fusion.Core QML-modul + a munkamenet-busz (aktiválás)
"""
import os
import subprocess
import sys
import tempfile
import time

CORE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))), "core")
QML_DIR = os.path.join(os.path.dirname(CORE_DIR), "qml")
IMPLS = ("python", "cpp")


def _cfg():
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "fusion", "core-impl")


def selected():
    try:
        v = open(_cfg()).read().strip()
    except OSError:
        v = ""
    if v in IMPLS:
        return v
    return "cpp" if cpp_available() else "python"     # 0.0.94: István döntése — a Core nyelve C++


def cpp_available():
    return os.access(os.path.join(CORE_DIR, "fusiond-cpp"), os.X_OK)


def _gio():
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
    return Gio, GLib


def _conn(address=None):
    Gio, _ = _gio()
    if address:
        return Gio.DBusConnection.new_for_address_sync(
            address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
    return Gio.bus_get_sync(Gio.BusType.SESSION, None)


def _ping(conn, timeout_ms=5000):
    _, GLib = _gio()
    t = time.perf_counter()
    r = conn.call_sync("org.fusionos.Core", "/org/fusionos/Core", "org.fusionos.Core", "Ping", None,
                       GLib.VariantType("(s)"), 0, timeout_ms, None).unpack()[0]
    return r, (time.perf_counter() - t) * 1000


def _get_all(conn, path, iface):
    _, GLib = _gio()
    return conn.call_sync("org.fusionos.Core", path, "org.freedesktop.DBus.Properties", "GetAll",
                          GLib.Variant("(s)", (iface,)), GLib.VariantType("(a{sv})"), 0, 5000, None).unpack()[0]


VOLUME_KEYS = ("device", "name", "fstype", "mountpoint", "kind", "size", "free", "readonly")


def volumes(timeout_ms=3000):
    """a kötetek a Core Storage moduljából (0.0.97): [{"device", "name", "fstype", "mountpoint", "kind", "size",
    "free", "readonly"}], vagy None, ha a Core / a modul nem érhető el (pl. a Python-változat fut)"""
    try:
        _, GLib = _gio()
        conn = _conn()
        r = conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Storage", "org.freedesktop.DBus.Properties", "Get",
                           GLib.Variant("(ss)", ("org.fusionos.Core.Storage", "Volumes")), GLib.VariantType("(v)"), 0,
                           timeout_ms, None).unpack()[0]
        return [dict(zip(VOLUME_KEYS, v)) for v in r]
    except Exception:
        return None


PROCESS_KEYS = ("pid", "ppid", "uid", "name", "state", "cpu", "rss")


def processes(timeout_ms=3000):
    """a folyamatok a Core Process moduljából (0.0.101): [{"pid", "ppid", "uid", "name", "state", "cpu", "rss"}] —
    a cpu (%) az előző Processes-hívás óta; None, ha a Core / a modul nem érhető el"""
    try:
        _, GLib = _gio()
        r = _conn().call_sync("org.fusionos.Core", "/org/fusionos/Core/Process", "org.fusionos.Core.Process",
                              "Processes", None, GLib.VariantType("(a(uuussdt))"), 0, timeout_ms, None).unpack()[0]
        return [dict(zip(PROCESS_KEYS, v)) for v in r]
    except Exception:
        return None


def status():
    out = {"running": False, "implementation": "", "version": "", "api": None, "modules": [], "pingMs": None,
           "selected": selected(), "cppAvailable": cpp_available()}
    try:
        conn = _conn()
        impl, ms = _ping(conn)                      # D-Bus-aktiválás: ha nem fut, ez elindítja
        c = _get_all(conn, "/org/fusionos/Core", "org.fusionos.Core")
        out.update(running=True, implementation=impl, version=c.get("Version", ""), api=c.get("ApiVersion"),
                   modules=list(c.get("Modules", [])), pingMs=round(ms, 2))
    except Exception as e:                          # nincs busz / nem indul — az állapot ezt mondja
        out["error"] = str(e)
    return out


def use(impl):
    if impl not in IMPLS:
        raise ValueError("python vagy cpp")
    if impl == "cpp" and not cpp_available():
        raise ValueError("a C++-változat nincs a rendszerképben (fusiond-cpp)")
    os.makedirs(os.path.dirname(_cfg()), exist_ok=True)
    with open(_cfg(), "w") as f:
        f.write(impl + "\n")
    # újraindítás: a systemd felhasználói egységén át (ha van), különben a futó példány leállítása (a következő
    # kérés D-Bus-aktiválással az újat indítja)
    if subprocess.run(["systemctl", "--user", "restart", "fusion-core.service"], capture_output=True).returncode != 0:
        subprocess.run(["pkill", "-u", str(os.getuid()), "-f", "fusiond(-cpp|\\.py)"], capture_output=True)
    return f"a Fusion Core megvalósítása: {impl}"


def _private_bus():
    tmp = tempfile.mkdtemp()
    conf = os.path.join(tmp, "bus.conf")
    with open(conf, "w") as f:
        f.write(f"""<busconfig><type>session</type><listen>unix:path={tmp}/bus</listen>
<policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy>
</busconfig>""")
    bus = subprocess.Popen(["dbus-daemon", f"--config-file={conf}", "--nofork", "--print-address"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return bus, bus.stdout.readline().strip()


def _try_impl(cmd, address):
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
    p = subprocess.Popen(cmd, env=env, stderr=subprocess.DEVNULL)
    try:
        conn = _conn(address)
        for _ in range(300):
            try:
                impl, _ms = _ping(conn, 500)
                pw = _get_all(conn, "/org/fusionos/Core/Power", "org.fusionos.Core.Power")
                return f"ok:{impl}" if "Percent" in pw else "hiba:power"
            except Exception:
                time.sleep(0.03)
        return "hiba:nem-indult"
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()


def selftest():
    """{"python": "ok:python", "cpp": "ok:cpp" | "nincs", "qml": "ok" | "hiba:…", "session": "ok:cpp" | "hiba:…",
        "network": "ok:<Wi-Fi-állapot>" | "nincs" (Python-változat) | "hiba:…",
        "devices": "ok:<szerepek száma>" | "nincs" (Python-változat) | "hiba:…",
        "storage": "ok:<kötetek száma>" | "nincs" (Python-változat) | "hiba:…",
        "graphics": "ok:<csatlakoztatott kijelzők>" | "nincs" (Python-változat) | "hiba:…",
        "process": "ok:<folyamatok száma>" | "nincs" (Python-változat) | "hiba:…"}"""
    res = {}
    bus, address = _private_bus()
    try:
        res["python"] = _try_impl([sys.executable, "-s", os.path.join(CORE_DIR, "fusiond.py")], address)
        res["cpp"] = _try_impl([os.path.join(CORE_DIR, "fusiond-cpp")], address) if cpp_available() else "nincs"
        # a QML-modul: betölthető-e a PyQt6 QML-motorjába (ahogy a Shell használja: QtQuick, mert a képben a
        # „QtQml” importhoz kellő QtQml.Models nincs — 0.0.94, ZBook), és ad-e adatot
        code = (
            "import sys\n"
            "from PyQt6.QtCore import QTimer, QUrl\n"
            "from PyQt6.QtGui import QGuiApplication\n"
            "from PyQt6.QtQml import QQmlEngine, QQmlComponent\n"
            "app = QGuiApplication(sys.argv)\n"
            f"e = QQmlEngine(); e.addImportPath({QML_DIR!r})\n"
            "c = QQmlComponent(e)\n"
            # 0.0.99: az adat is legyen olvasható (a Power.state üres, ha a QML-modul nem tudja kibontani az értéket —
            # 0.0.94–0.0.98: kettős variáns a C++-változatból), és ha van C++-változat, azzal (a képben az az alap)
            "c.setData(b'import QtQuick\\nimport Fusion.Core\\nItem { property bool ok: Power.available && Power.state.length > 0 }', QUrl('file:///t.qml'))\n"
            "o = c.create()\n"
            "if o is None:\n    print('hiba:' + ';'.join(x.toString() for x in c.errors())[:120]); sys.exit(0)\n"
            "def done():\n    print('ok' if o.property('ok') else 'hiba:nincs-adat'); app.quit()\n"
            "QTimer.singleShot(3000, done)\n"
            "app.exec()\n")
        impl_cmd = ([os.path.join(CORE_DIR, "fusiond-cpp")] if cpp_available()
                    else [sys.executable, "-s", os.path.join(CORE_DIR, "fusiond.py")])
        p = subprocess.Popen(impl_cmd, env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address), stderr=subprocess.DEVNULL)
        try:
            r = subprocess.run([sys.executable, "-s", "-c", code], capture_output=True, text=True, timeout=30,
                               env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address, QT_QPA_PLATFORM="offscreen"))
            res["qml"] = (r.stdout.strip().splitlines() or ["hiba:" + r.stderr.strip()[-120:]])[-1]
        except subprocess.TimeoutExpired:
            res["qml"] = "hiba:időtúllépés"
        finally:
            p.terminate()
    finally:
        bus.terminate()
    # a munkamenet-busz: D-Bus-aktiválással elindul-e (ahogy a Shell használja)
    try:
        conn = _conn()
        impl, _ms = _ping(conn, 10000)
        res["session"] = "ok:" + impl
        # 0.0.95: a Network modul (csak a C++-változatban) — a Wi-Fi állapota az iwd-ből
        try:
            n = _get_all(conn, "/org/fusionos/Core/Network", "org.fusionos.Core.Network")
            res["network"] = "ok:" + str(n.get("WifiState", "?"))
        except Exception:
            res["network"] = "nincs" if impl == "python" else "hiba:nincs-network"
        # 0.0.96: a Devices modul — a szerepek száma (a képben legalább a lézer és a nyomtató)
        try:
            d = _get_all(conn, "/org/fusionos/Core/Devices", "org.fusionos.Core.Devices")
            res["devices"] = "ok:%d" % len(d.get("Roles", []))
        except Exception:
            res["devices"] = "nincs" if impl == "python" else "hiba:nincs-devices"
        # 0.0.97: a Storage modul — a kötetek száma (a képben legalább a DATA)
        try:
            st = _get_all(conn, "/org/fusionos/Core/Storage", "org.fusionos.Core.Storage")
            res["storage"] = "ok:%d" % len(st.get("Volumes", []))
        except Exception:
            res["storage"] = "nincs" if impl == "python" else "hiba:nincs-storage"
        # 0.0.100: a Graphics modul — a csatlakoztatott kijelzők száma (a képben legalább a gép saját kijelzője)
        try:
            gx = _get_all(conn, "/org/fusionos/Core/Graphics", "org.fusionos.Core.Graphics")
            res["graphics"] = "ok:%d" % int(gx.get("ConnectedOutputs", 0))
        except Exception:
            res["graphics"] = "nincs" if impl == "python" else "hiba:nincs-graphics"
        # 0.0.101: a Process modul — a folyamatok száma
        try:
            pr = _get_all(conn, "/org/fusionos/Core/Process", "org.fusionos.Core.Process")
            res["process"] = "ok:%d" % int(pr.get("ProcessCount", 0))
        except Exception:
            res["process"] = "nincs" if impl == "python" else "hiba:nincs-process"
    except Exception as e:
        res["session"] = "hiba:" + str(e)[:80]
    return res
