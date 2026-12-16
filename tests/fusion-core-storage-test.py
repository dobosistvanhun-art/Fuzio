#!/usr/bin/env python3
"""Fusion Core — Storage modul teszt (0.0.97, C++): hamis /sys/block, hamis udev-adatbázis, hamis csatoláslista;
a fusiond-cpp egy saját munkamenet-buszon. Ellenőrzi: a kötetek listája (a Fúzió saját partíciói kimaradnak, a DATA
benne van, címke \\x20-kódolással, a csatolt kötet szabad helye), egy pendrive bedugása és csatolása (Refresh-re,
jelzéssel), a kihúzás, és hogy változatlan állapotban nincs fölösleges jelzés. (A valódi udev- és csatolás-jelzések
csak a gépen próbálhatók.)

    python3 tests/fusion-core-storage-test.py --cpp <fusiond-cpp>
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


def disk(sysfs, udev, name, majmin, removable="0", sectors=1000, udevprops=None, parts=()):
    d = os.path.join(sysfs, "block", name)
    write(os.path.join(d, "dev"), majmin + "\n")
    write(os.path.join(d, "removable"), removable + "\n")
    write(os.path.join(d, "size"), f"{sectors}\n")
    write(os.path.join(d, "ro"), "0\n")
    write(os.path.join(udev, "b" + majmin), "".join(f"E:{k}={v}\n" for k, v in (udevprops or {}).items()))
    for pname, pmm, psec, props in parts:
        p = os.path.join(d, pname)
        write(os.path.join(p, "dev"), pmm + "\n")
        write(os.path.join(p, "partition"), "1\n")
        write(os.path.join(p, "size"), f"{psec}\n")
        write(os.path.join(p, "ro"), "0\n")
        write(os.path.join(udev, "b" + pmm), "".join(f"E:{k}={v}\n" for k, v in props.items()))


def main():
    cpp = sys.argv[sys.argv.index("--cpp") + 1]
    tmp = tempfile.mkdtemp()
    sesb, addr = bus(tmp)
    sysfs, udev, run = os.path.join(tmp, "sys"), os.path.join(tmp, "udev"), os.path.join(tmp, "run")
    mounts = os.path.join(tmp, "mounts")
    data_mp = os.path.join(tmp, "data")
    os.makedirs(data_mp)
    write(os.path.join(run, "boot-disk"), "sda\n")
    # a Fúzió lemeze: ESP, FUSION_A, FUSION_B (erofs-t hordozó ext4), FUSION_DATA
    disk(sysfs, udev, "sda", "8:0", sectors=1000000, parts=[
        ("sda1", "8:1", 1000, {"ID_FS_TYPE": "vfat", "ID_PART_ENTRY_NAME": "ESP"}),
        ("sda2", "8:2", 1000, {"ID_FS_TYPE": "ext4", "ID_PART_ENTRY_NAME": "FUSION_A"}),
        ("sda3", "8:3", 1000, {"ID_FS_TYPE": "ext4", "ID_PART_ENTRY_NAME": "FUSION_B"}),
        ("sda4", "8:4", 900000, {"ID_FS_TYPE": "ext4", "ID_PART_ENTRY_NAME": "FUSION_DATA"}),
        ("sda5", "8:5", 1000, {"ID_FS_TYPE": "swap"})])
    # egy második belső lemez (pl. a régi Windows) és egy hurokeszköz
    disk(sysfs, udev, "nvme0n1", "259:0", sectors=2000000, parts=[
        ("nvme0n1p1", "259:1", 2000000, {"ID_FS_TYPE": "ntfs", "ID_FS_LABEL": "Windows", "ID_FS_LABEL_ENC": "Windows"})])
    disk(sysfs, udev, "loop0", "7:0", udevprops={"ID_FS_TYPE": "squashfs"})
    write(mounts, f"/dev/sda4 {data_mp} ext4 rw,relatime 0 0\nproc /proc proc rw 0 0\n")
    cdir = os.path.join(tmp, "core")
    shutil.copytree(os.path.join(ROOT, "desktop/core/dbus"), os.path.join(cdir, "dbus"))
    shutil.copy2(cpp, os.path.join(cdir, "fusiond-cpp"))
    print("Fusion Core — Storage (hamis /sys/block, udev, csatolások)")
    conn = Gio.DBusConnection.new_for_address_sync(
        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=addr, FUSION_CORE_SYSFS=sysfs, FUSION_CORE_UDEV=udev,
               FUSION_CORE_RUN=run, FUSION_CORE_MOUNTS=mounts, FUSION_MEDIA_DIR=os.path.join(tmp, "media"),
               FUSION_DEVICES_ROLES=os.path.join(tmp, "roles"), FUSION_DEV=os.path.join(tmp, "dev/fusion"))
    p = subprocess.Popen([os.path.join(cdir, "fusiond-cpp")], env=env)
    changes = []
    conn.signal_subscribe("org.fusionos.Core", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                          "/org/fusionos/Core/Storage", None, 0, lambda *a: changes.append(a[5].unpack()[1]))

    def vols():
        try:
            return [tuple(v) for v in conn.call_sync(
                "org.fusionos.Core", "/org/fusionos/Core/Storage", "org.freedesktop.DBus.Properties", "GetAll",
                GLib.Variant("(s)", ("org.fusionos.Core.Storage",)), GLib.VariantType("(a{sv})"), 0, 2000,
                None).unpack()[0].get("Volumes", [])]
        except GLib.Error:
            return None

    def refresh():
        conn.call_sync("org.fusionos.Core", "/org/fusionos/Core/Storage", "org.fusionos.Core.Storage", "Refresh",
                       None, None, 0, 2000, None)
    try:
        spin(lambda: vols() is not None, 5)
        v = vols()
        names = [x[0] for x in v]
        check("a Fúzió saját partíciói (ESP, FUSION_A/B), a swap és a hurokeszköz kimarad",
              names == ["/dev/nvme0n1p1", "/dev/sda4"], names)
        data = next((x for x in v if x[0] == "/dev/sda4"), None)
        check("DATA: név, fajta, csatolási pont, méret, szabad hely",
              data and data[1] == "DATA" and data[4] == "data" and data[3] == data_mp and data[5] == 900000 * 512
              and data[6] > 0 and data[7] is False, data)
        win = next((x for x in v if x[0] == "/dev/nvme0n1p1"), None)
        check("belső NTFS: Windows, internal, csatolatlan (szabad hely 0)",
              win == ("/dev/nvme0n1p1", "Windows", "ntfs", "", "internal", 2000000 * 512, 0, False), win)
        # pendrive bedugása (partíció nélkül, címke szóközzel), majd csatolása
        changes.clear()
        disk(sysfs, udev, "sdb", "8:16", removable="1", sectors=4000,
             udevprops={"ID_FS_TYPE": "vfat", "ID_FS_LABEL": "MY_STICK", "ID_FS_LABEL_ENC": "MY\\x20STICK", "ID_BUS": "usb"})
        refresh()
        check("pendrive bedugva → removable, címke „MY STICK” (jelzésből)",
              spin(lambda: any(("/dev/sdb", "MY STICK", "vfat", "", "removable", 4000 * 512, 0, False)
                               in [tuple(x) for x in c.get("Volumes", [])] for c in changes)), changes)
        stick = os.path.join(tmp, "media", "MY STICK")
        os.makedirs(stick)
        with open(mounts, "a") as f:
            f.write(f"/dev/sdb {stick.replace(' ', chr(92) + '040')} vfat ro,nosuid 0 0\n")
        changes.clear()
        refresh()
        got = spin(lambda: any(any(x[0] == "/dev/sdb" and x[3] == stick and x[7] is True and x[6] > 0
                                   for x in c.get("Volumes", [])) for c in changes))
        check("csatolva (\\040 → szóköz), csak olvasható, szabad hely", got, changes)
        changes.clear()
        shutil.rmtree(os.path.join(sysfs, "block", "sdb"))
        refresh()
        check("kihúzva → eltűnik a listából",
              spin(lambda: any("Volumes" in c and all(x[0] != "/dev/sdb" for x in c["Volumes"]) for c in changes)),
              changes)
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
