"""a gép hardvere és pillanatnyi terhelése (0.0.90) — csak olvas, root nélkül; a Beállítások → Hardver oldal, a
Feladatkezelő „Teljesítmény” füle és a `fusion hwinfo` parancs használja.

    inventory()          a gép, processzor, memória, grafika, lemezek, hálózat, hang, USB, akku, hőmérők, kernel
    Monitor().sample()   egy mérés: processzor (összesen és magonként), memória, swap, lemez- és hálózati forgalom,
                         hőmérsékletek — két hívás közti különbségből (az első hívás csak alapot vesz)

A gyökér (sys / proc) a tesztekhez átirányítható: inventory(sysfs="/tmp/x/sys", procfs="/tmp/x/proc").
"""
import os
import re
import time

from . import RUN


def _read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return default


def _int(s, default=0):
    try:
        return int(str(s).strip())
    except (TypeError, ValueError):
        return default


def human(n):
    """bájt → „1,5 GB” (1024-es váltószám, magyar tizedesvessző)"""
    n = float(n)
    for unit in ("B", "kB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return (f"{n:.0f} {unit}" if unit == "B" or n >= 100 else f"{n:.1f} {unit}").replace(".", ",")
        n /= 1024
    return f"{n:.1f} TB"


def _meminfo(procfs):
    mem = {}
    for line in _read(os.path.join(procfs, "meminfo")).splitlines():
        k, _, v = line.partition(":")
        if v.split():
            mem[k] = _int(v.split()[0]) * 1024
    return mem


# --- PCI-eszközök nevei: a pci.ids, ha van (hwdata / pciutils); különben az azonosító ---
_PCI_IDS = None


def _pci_names():
    global _PCI_IDS
    if _PCI_IDS is not None:
        return _PCI_IDS
    _PCI_IDS = {}
    for p in ("/usr/share/misc/pci.ids", "/usr/share/hwdata/pci.ids", "/usr/share/pci.ids"):
        try:
            ven = None
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("#") or not line.strip():
                        continue
                    if line.startswith("C "):           # az osztálylista a fájl végén: ott már nincs több eszköz
                        break
                    if not line.startswith("\t"):
                        ven = line[:4].lower()
                        _PCI_IDS[ven] = line[6:].strip()
                    elif not line.startswith("\t\t") and ven:
                        _PCI_IDS[ven + ":" + line[1:5].lower()] = line[7:].strip()
            break
        except OSError:
            continue
    return _PCI_IDS


def _pci_name(vendor, device):
    ids = _pci_names()
    v, d = vendor.lower().replace("0x", ""), device.lower().replace("0x", "")
    return ids.get(f"{v}:{d}") or "", ids.get(v) or ""


def _pci_devices(sysfs, cls_prefix):
    out = []
    base = os.path.join(sysfs, "bus", "pci", "devices")
    try:
        slots = sorted(os.listdir(base))
    except OSError:
        return out
    for s in slots:
        d = os.path.join(base, s)
        cls = _read(os.path.join(d, "class")).lower()
        if not cls.startswith(cls_prefix):
            continue
        ven, dev = _read(os.path.join(d, "vendor")), _read(os.path.join(d, "device"))
        name, vname = _pci_name(ven, dev)
        drv = os.path.basename(os.path.realpath(os.path.join(d, "driver"))) if os.path.exists(os.path.join(d, "driver")) else ""
        out.append({"slot": s, "id": f"{ven.replace('0x', '')}:{dev.replace('0x', '')}", "vendor": vname,
                    "name": name or f"PCI {ven}:{dev}", "driver": drv, "bootVga": _read(os.path.join(d, "boot_vga")) == "1",
                    "path": d})
    return out


def _hwmon(sysfs):
    """[{"chip", "label", "c"}] — minden hőmérő (°C)"""
    out = []
    base = os.path.join(sysfs, "class", "hwmon")
    try:
        mons = sorted(os.listdir(base))
    except OSError:
        return out
    for m in mons:
        d = os.path.join(base, m)
        chip = _read(os.path.join(d, "name"), m)
        try:
            files = sorted(f for f in os.listdir(d) if re.match(r"temp\d+_input$", f))
        except OSError:
            continue
        for f in files:
            v = _int(_read(os.path.join(d, f)), None)
            if v is None or v <= 0:
                continue
            n = f[:-6]
            out.append({"chip": chip, "label": _read(os.path.join(d, n + "_label")) or n, "c": round(v / 1000, 1)})
    return out


def _cpu(procfs, sysfs):
    info = _read(os.path.join(procfs, "cpuinfo"))
    model = next((l.split(":", 1)[1].strip() for l in info.splitlines() if l.startswith("model name")), "")
    threads = len([l for l in info.splitlines() if l.startswith("processor")]) or (os.cpu_count() or 0)
    cores = len({(l1, l2) for l1, l2 in re.findall(r"physical id\s*:\s*(\d+).*?core id\s*:\s*(\d+)", info, re.S)}) or threads
    cpu0 = os.path.join(sysfs, "devices", "system", "cpu", "cpu0", "cpufreq")
    fmax, fmin = _int(_read(os.path.join(cpu0, "cpuinfo_max_freq"))), _int(_read(os.path.join(cpu0, "cpuinfo_min_freq")))
    gov = _read(os.path.join(cpu0, "scaling_governor"))
    flags = next((l.split(":", 1)[1].split() for l in info.splitlines() if l.startswith("flags")), [])
    return {"model": model or "?", "cores": cores, "threads": threads,
            "maxMHz": fmax // 1000, "minMHz": fmin // 1000, "governor": gov,
            "virtualization": "VT-x" if "vmx" in flags else ("AMD-V" if "svm" in flags else "")}


def _disks(sysfs):
    out = []
    base = os.path.join(sysfs, "block")
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return out
    for n in names:
        if n.startswith(("loop", "ram", "zram", "dm-", "sr", "md")):
            continue
        d = os.path.join(base, n)
        size = _int(_read(os.path.join(d, "size"))) * 512
        if size <= 0:
            continue
        model = _read(os.path.join(d, "device", "model")) or _read(os.path.join(d, "device", "name"))
        rot = _read(os.path.join(d, "queue", "rotational")) == "1"
        rem = _read(os.path.join(d, "removable")) == "1"
        real = os.path.realpath(d)
        bus = "NVMe" if n.startswith("nvme") else ("USB" if "/usb" in real else ("SD-kártya" if n.startswith("mmc") else
                                                                           ("virtuális" if n.startswith("vd") else "SATA")))
        out.append({"name": n, "model": model, "size": human(size), "bytes": size,
                    "kind": "HDD" if rot else "SSD", "bus": bus, "removable": rem or bus == "USB"})
    return out


def _net(sysfs):
    out = []
    base = os.path.join(sysfs, "class", "net")
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return out
    for n in names:
        d = os.path.join(base, n)
        if n == "lo" or not os.path.exists(os.path.join(d, "device")):
            continue                                    # csak valódi (eszközhöz tartozó) csatolók
        wifi = os.path.exists(os.path.join(d, "wireless")) or os.path.exists(os.path.join(d, "phy80211"))
        drv = os.path.basename(os.path.realpath(os.path.join(d, "device", "driver")))
        speed = _int(_read(os.path.join(d, "speed")), -1)
        out.append({"name": n, "type": "Wi-Fi" if wifi else "Ethernet", "driver": drv,
                    "state": _read(os.path.join(d, "operstate")), "speed": f"{speed} Mbit/s" if speed > 0 else ""})
    return out


def _usb(sysfs):
    out = []
    base = os.path.join(sysfs, "bus", "usb", "devices")
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return out
    for n in names:
        d = os.path.join(base, n)
        if ":" in n or n.startswith("usb"):
            continue                                    # csatolók és a gyökér-elosztók nem
        prod = _read(os.path.join(d, "product"))
        if not prod and not _read(os.path.join(d, "idVendor")):
            continue
        out.append({"id": f"{_read(os.path.join(d, 'idVendor'))}:{_read(os.path.join(d, 'idProduct'))}",
                    "name": prod or "USB-eszköz", "vendor": _read(os.path.join(d, "manufacturer")),
                    "speed": _read(os.path.join(d, "speed"))})
    return out


def _sound(procfs):
    out = []
    for line in _read(os.path.join(procfs, "asound", "cards")).splitlines():
        m = re.match(r"\s*\d+\s+\[[^\]]*\]:\s*(.*?)\s+-\s+(.*)$", line)
        if m:
            out.append({"driver": m.group(1).strip(), "name": m.group(2).strip()})
    return out


def _codecs(procfs):
    """a HDA-hangkodekek neve (/proc/asound/card*/codec#*): pl. „IDT 92HD91BXX”"""
    out = []
    base = os.path.join(procfs, "asound")
    try:
        cards = sorted(c for c in os.listdir(base) if c.startswith("card"))
    except OSError:
        return out
    for c in cards:
        try:
            files = sorted(f for f in os.listdir(os.path.join(base, c)) if f.startswith("codec#"))
        except OSError:
            continue
        for f in files:
            first = _read(os.path.join(base, c, f)).splitlines()[:1]
            if first and first[0].startswith("Codec:"):
                out.append(first[0][6:].strip())
    return out


def _battery(sysfs):
    base = os.path.join(sysfs, "class", "power_supply")
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return None
    for n in names:
        d = os.path.join(base, n)
        if _read(os.path.join(d, "type")) != "Battery":
            continue
        full = _int(_read(os.path.join(d, "energy_full")) or _read(os.path.join(d, "charge_full")))
        design = _int(_read(os.path.join(d, "energy_full_design")) or _read(os.path.join(d, "charge_full_design")))
        return {"name": n, "model": _read(os.path.join(d, "model_name")), "vendor": _read(os.path.join(d, "manufacturer")),
                "tech": _read(os.path.join(d, "technology")), "status": _read(os.path.join(d, "status")),
                "percent": _int(_read(os.path.join(d, "capacity")), None),
                "health": round(100.0 * full / design) if full and design else None,
                "cycles": _int(_read(os.path.join(d, "cycle_count")), None)}
    return None


def _gpu_extra(g, sysfs):
    """a grafikus kártya kiegészítői: videómemória (ha a driver megmondja), hőmérséklet (hwmon)"""
    d = g["path"]
    vram = _int(_read(os.path.join(d, "mem_info_vram_total")))          # amdgpu
    temp = None
    try:
        for m in sorted(os.listdir(os.path.join(d, "hwmon"))):
            v = _int(_read(os.path.join(d, "hwmon", m, "temp1_input")), None)
            if v:
                temp = round(v / 1000)
                break
    except OSError:
        pass
    return {"vram": human(vram) if vram else "", "tempC": temp}


def inventory(sysfs="/sys", procfs="/proc", run_dir=None):
    dmi = os.path.join(sysfs, "class", "dmi", "id")
    mem = _meminfo(procfs)
    gpus = []
    for g in _pci_devices(sysfs, "0x03"):
        g.update(_gpu_extra(g, sysfs))
        g.pop("path", None)
        gpus.append(g)
    disp = {}
    try:
        from . import hardware
        disp = hardware.display(os.path.join(run_dir or RUN, "hardware", "display.env"))
        disp.pop("raw", None)
    except Exception:            # a Hardware Layer állapota nélkül is kell a lista
        pass
    zram = _int(_read(os.path.join(sysfs, "block", "zram0", "disksize")))
    return {
        "machine": {"vendor": _read(os.path.join(dmi, "sys_vendor")), "product": _read(os.path.join(dmi, "product_name")),
                    "version": _read(os.path.join(dmi, "product_version")), "board": _read(os.path.join(dmi, "board_name")),
                    "bios": " ".join(x for x in (_read(os.path.join(dmi, "bios_vendor")), _read(os.path.join(dmi, "bios_version")),
                                                 _read(os.path.join(dmi, "bios_date"))) if x),
                    "firmware": "UEFI" if os.path.isdir(os.path.join(sysfs, "firmware", "efi")) else "BIOS (legacy)"},
        "cpu": _cpu(procfs, sysfs),
        "memory": {"total": human(mem.get("MemTotal", 0)), "totalBytes": mem.get("MemTotal", 0),
                   "swap": human(mem.get("SwapTotal", 0)), "zram": human(zram) if zram else ""},
        "gpus": gpus,
        "display": disp,
        "disks": _disks(sysfs),
        "network": _net(sysfs),
        "sound": _sound(procfs),
        "codecs": _codecs(procfs),
        "usb": _usb(sysfs),
        "battery": _battery(sysfs),
        "sensors": _hwmon(sysfs),
        "kernel": os.uname().release if sysfs == "/sys" else _read(os.path.join(procfs, "sys", "kernel", "osrelease")),
    }


class Monitor:
    """pillanatnyi terhelés két mérés különbségéből; Monitor(procfs=…, sysfs=…) a tesztekhez"""

    def __init__(self, procfs="/proc", sysfs="/sys"):
        self.procfs, self.sysfs = procfs, sysfs
        self._cpu = None
        self._disk = None
        self._net = None
        self._t = None

    def _cpu_times(self):
        out = []
        for line in _read(os.path.join(self.procfs, "stat")).splitlines():
            if not line.startswith("cpu"):
                break
            v = [int(x) for x in line.split()[1:]]
            idle = v[3] + (v[4] if len(v) > 4 else 0)
            out.append((sum(v[:8]), idle))
        return out

    def _disk_bytes(self):
        r = w = 0
        try:
            whole = {n for n in os.listdir(os.path.join(self.sysfs, "block"))
                     if not n.startswith(("loop", "ram", "zram", "dm-", "sr", "md"))}
        except OSError:
            whole = set()
        for line in _read(os.path.join(self.procfs, "diskstats")).splitlines():
            p = line.split()
            if len(p) < 10 or p[2] not in whole:
                continue                    # csak a teljes lemezek (a partíciók nem, különben kétszer számolna)
            r += int(p[5]) * 512
            w += int(p[9]) * 512
        return r, w

    def _net_bytes(self):
        rx = tx = 0
        for line in _read(os.path.join(self.procfs, "net", "dev")).splitlines()[2:]:
            name, _, rest = line.partition(":")
            if name.strip() == "lo" or not rest.split():
                continue
            v = rest.split()
            rx += int(v[0])
            tx += int(v[8])
        return rx, tx

    def sample(self):
        now = time.monotonic()
        cpu, disk, net = self._cpu_times(), self._disk_bytes(), self._net_bytes()
        dt = (now - self._t) if self._t else 0
        pct = []
        if self._cpu and len(self._cpu) == len(cpu):
            for (t0, i0), (t1, i1) in zip(self._cpu, cpu):
                dtot = t1 - t0
                pct.append(round(100.0 * (dtot - (i1 - i0)) / dtot, 1) if dtot > 0 else 0.0)
        rate = lambda a, b: max(0, int((b - a) / dt)) if dt > 0 else 0  # noqa: E731
        res = {
            "cpu": pct[0] if pct else 0.0, "cores": pct[1:],
            "diskRead": rate(self._disk[0], disk[0]) if self._disk else 0,
            "diskWrite": rate(self._disk[1], disk[1]) if self._disk else 0,
            "netRx": rate(self._net[0], net[0]) if self._net else 0,
            "netTx": rate(self._net[1], net[1]) if self._net else 0,
        }
        mem = _meminfo(self.procfs)
        tot = mem.get("MemTotal", 0) or 1
        used = tot - mem.get("MemAvailable", 0)
        st, sf = mem.get("SwapTotal", 0), mem.get("SwapFree", 0)
        res.update({"mem": round(100.0 * used / tot, 1), "memUsed": human(used), "memTotal": human(tot),
                    "swap": round(100.0 * (st - sf) / st, 1) if st else 0.0, "swapUsed": human(st - sf), "swapTotal": human(st)})
        temps = _hwmon(self.sysfs)
        cpu_t = [t["c"] for t in temps if t["chip"] in ("coretemp", "k10temp", "zenpower")]
        gpu_t = [t["c"] for t in temps if t["chip"] in ("nouveau", "amdgpu", "radeon", "i915", "xe")]
        res.update({"cpuTemp": max(cpu_t) if cpu_t else None, "gpuTemp": max(gpu_t) if gpu_t else None,
                    "temps": temps})
        self._cpu, self._disk, self._net, self._t = cpu, disk, net, now
        return res
