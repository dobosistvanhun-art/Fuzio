#!/usr/bin/env python3
"""Fusion Core — Graphics modul teszt (0.0.100, C++): hamis /sys/class/drm és hamis Hardware Layer-állapot
(display.env); a fusiond-cpp egy saját munkamenet-buszon. Ellenőrzi: a profil és a meghajtó állapota (shell-idézés),
a kártya (meghajtó, PCI-azonosító), a csatlakozók; egy külső monitor bedugása és kihúzása (Refresh-re, jelzéssel);
a display.env cseréje (inotify, jelzéssel); nincs fölösleges jelzés.

    python3 tests/fusion-core-graphics-test.py --cpp <fusiond-cpp>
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


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def connector(drm, name, status, enabled, modes=""):
    d = os.path.join(drm, name)
    write(os.path.join(d, "status"), status + "\n")
    write(os.path.join(d, "enabled"), enabled + "\n")
    write(os.path.join(d, "modes"), modes)


def main():
    cpp = sys.argv[sys.argv.index("--cpp") + 1]
    tmp = tempfile.mkdtemp()
    sesb, addr = bus(tmp)
    sysfs, run = os.path.join(tmp, "sys"), os.path.join(tmp, "run")
    drm = os.path.join(sysfs, "class/drm")
    # a kártya: nouveau, 10de:0ff6, elsődleges (a driver egy symlink, mint a valódi sysfs-ben)
    dev = os.path.join(tmp, "pci/0000:01:00.0")
    write(os.path.join(dev, "vendor"), "0x10de\n")
    write(os.path.join(dev, "device"), "0x0ff6\n")
    write(os.path.join(dev, "boot_vga"), "1\n")
    os.makedirs(os.path.join(tmp, "drivers/nouveau"))
    os.symlink(os.path.join(tmp, "drivers/nouveau"), os.path.join(dev, "driver"))
    os.makedirs(os.path.join(drm, "card0"))
    os.symlink(dev, os.path.join(drm, "card0", "device"))
    os.makedirs(os.path.join(drm, "renderD128"))
    connector(drm, "card0-eDP-1", "connected", "enabled", "1920x1080\n1680x1050\n")
    connector(drm, "card0-HDMI-A-1", "disconnected", "disabled")
    write(os.path.join(run, "hardware/display.env"),
          "FUSION_DISPLAY_STATUS='ok'\nFUSION_DISPLAY_PROFILE='nvidia-nouveau'\n"
          "FUSION_DISPLAY_PROFILE_NAME='NVIDIA (Nouveau, nyílt meghajtó)'\nFUSION_DISPLAY_DRIVER_STATE='loaded'\n"
          "FUSION_DISPLAY_XORG_DRIVER='modesetting'\nFUSION_DISPLAY_MESSAGE='a gép '\\''Kepler'\\'' GPU-ja'\n")
    cdir = os.path.join(tmp, "core")
    shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
    shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
    print("Fusion Core — Graphics (hamis /sys/class/drm, display.env)")
    conn = Gio.DBusConnection.new_for_address_sync(
        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=addr, FUSION_CORE_SYSFS=sysfs, FUSION_CORE_RUN=run,
               FUSION_CORE_UDEV=os.path.join(tmp, "udev"), FUSION_CORE_MOUNTS=os.path.join(tmp, "mounts"),
               FUSION_DEVICES_ROLES=os.path.join(tmp, "roles"), FUSION_DEV=os.path.join(tmp, "dev/fusion"))
    p = subprocess.Popen([os.path.join(cdir, "fusiond-cpp")], env=env)
    changes = []
    conn.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                          "/org/fusionos/Core/Graphics", None, 0, lambda *a: changes.append(a[5].unpack()[1]))

    def props():
        try:
            return conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Graphics", "org.freedesktop.DBus.Properties",
                                  "GetAll", GLib.Variant("(s)", ("org.fusionos.Core.Graphics",)),
                                  GLib.VariantType("(a{sv})"), 0, 2000, None).unpack()[0]
        except GLib.Error:
            return None

    def refresh():
        conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Graphics", "org.fusionos.Core.Graphics", "Refresh",
                       None, None, 0, 2000, None)
    try:
        spin(lambda: props() is not None, 5)
        g = props()
        check("profil, állapot, meghajtó, üzenet (shell-idézés)",
              g["Profile"] == "nvidia-nouveau" and g["ProfileName"] == "NVIDIA (Nouveau, nyílt meghajtó)"
              and g["Status"] == "ok" and g["DriverState"] == "loaded" and g["XorgDriver"] == "modesetting"
              and g["Message"] == "a gép 'Kepler' GPU-ja", g)
        check("kártya: card0, nouveau, 10de:0ff6, elsődleges (a renderD128 nem kártya)",
              [tuple(x) for x in g["Gpus"]] == [("card0", "nouveau", "10de:0ff6", True)], g["Gpus"])
        check("csatlakozók: eDP-1 csatlakoztatva 1920x1080, HDMI-A-1 nem; 1 kijelző",
              [tuple(x) for x in g["Outputs"]] == [("HDMI-A-1", "card0", False, False, ""),
                                                   ("eDP-1", "card0", True, True, "1920x1080")]
              and g["ConnectedOutputs"] == 1, g["Outputs"])
        changes.clear()
        connector(drm, "card0-HDMI-A-1", "connected", "enabled", "2560x1440\n1920x1080\n")
        refresh()
        check("külső monitor be → HDMI-A-1 2560x1440, 2 kijelző (jelzésből)",
              spin(lambda: any(c.get("ConnectedOutputs") == 2 and ("HDMI-A-1", "card0", True, True, "2560x1440")
                               in [tuple(x) for x in c.get("Outputs", [])] for c in changes)), changes)
        changes.clear()
        connector(drm, "card0-HDMI-A-1", "disconnected", "disabled")
        refresh()
        check("kihúzva → 1 kijelző", spin(lambda: any(c.get("ConnectedOutputs") == 1 for c in changes)), changes)
        changes.clear()
        envf = os.path.join(run, "hardware/display.env")
        write(envf + ".tmp", open(envf).read().replace("'loaded'", "'fallback'"))
        os.rename(envf + ".tmp", envf)              # ahogy a fusion-hwprobe írja
        check("display.env csere → DriverState fallback (inotify, jelzésből)",
              spin(lambda: any(c.get("DriverState") == "fallback" for c in changes)), changes)
        changes.clear()
        refresh()
        spin(lambda: False, 0.4)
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
