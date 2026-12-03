#!/usr/bin/python3
"""Fúzió — DOS-játékok (fusion-dos): MS-DOS-játékok futtatása DOSBoxszal, Norton Commander-szerű felülettel.

A DOSBox a háttérben dolgozik: a felület elkészíti a beállítását (C: meghajtó = a játék mappája, CD-kép D:-ként,
teljes képernyő, egér), elindítja a játékot, és a játékból kilépve a DOSBox is bezárul. DOS-parancssort a
felhasználó nem lát.

    fusion-dos                      a felület (bal panel: Játékaim, jobb panel: Letöltések / Tárhely / …)
    fusion-dos <fájl vagy mappa>    a felület, a jobb panelen ezzel a mappával
    fusion-dos --run <játék mappája | .exe/.com/.bat>   indítás felület nélkül
    fusion-dos --selftest [munkakönyvtár]               önteszt (QEMU-ban és a ZBookon is fut)

A játékok helye: ~/DOS-játékok (a DATA-n, a mentés része); minden játék egy mappa, a beállítása a mappában
(.fusion-dos.json). Telepítés: egy .zip / .7z / .tar(.gz) vagy egy mappa a jobb panelről (F5).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib"))

LIB = os.environ.get("FUSION_DOS_LIB") or os.path.expanduser("~/DOS-játékok")
STATE_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "fusion", "dos")
LOG_DIR = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "fusion", "dos")
META = ".fusion-dos.json"
RUNNABLE = (".exe", ".com", ".bat")
ARCHIVES = (".zip", ".7z", ".rar", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")
CDIMAGES = (".iso", ".cue")
# nem a játék indítója: telepítők, hangkártya-beállítók, segédprogramok, DOS-extenderek
NOT_GAME = re.compile(r"^(setup|install|instal|inst|config|cfg|setsound|sound|setsnd|setblast|uninst|uninstal|readme|"
                      r"read|catalog|order|patch|update|upgrade|vesa|univbe|dos4gw|dos32a|pmodew|cwsdpmi|pkunzip|"
                      r"pkzip|unzip|lha|arj|go32|loadfix|mouse|ctmouse|keyb|mode|help|manual|info|intro|credits|"
                      r"sbconfig|mt32|unpack|deice|ice)\b", re.I)
SETUP = re.compile(r"^(setup|setsound|sound|setsnd|config|install|instal|sbconfig)$", re.I)
CYCLES = ("auto", "max", "3000", "8000", "20000", "50000")


class DosError(Exception):
    pass


# ---- fájlok, helyek ----------------------------------------------------------------------------

def ext_of(name):
    n = name.lower()
    for e in (".tar.gz", ".tar.bz2", ".tar.xz"):
        if n.endswith(e):
            return e
    return os.path.splitext(n)[1]


def kind_of(path, name):
    if os.path.isdir(path):
        return "dir"
    e = ext_of(name)
    if e in RUNNABLE:
        return "run"
    if e in ARCHIVES:
        return "archive"
    if e in CDIMAGES:
        return "cd"
    return "file"


def list_dir(path):
    """egy mappa tartalma a panelnek: előbb a mappák, aztán a fájlok, név szerint; a rejtett fájlok nélkül"""
    path = os.path.abspath(path)
    try:
        names = os.listdir(path)
    except OSError as e:
        raise DosError(f"{path}: {e.strerror}")
    out = []
    for n in names:
        if n.startswith("."):
            continue
        p = os.path.join(path, n)
        try:
            st = os.stat(p)
        except OSError:
            continue
        k = kind_of(p, n)
        out.append({"name": n, "path": p, "kind": k, "size": 0 if k == "dir" else st.st_size, "mtime": st.st_mtime})
    out.sort(key=lambda i: (i["kind"] != "dir", i["name"].lower()))
    if path != "/":
        out.insert(0, {"name": "..", "path": os.path.dirname(path), "kind": "up", "size": 0, "mtime": 0})
    return {"path": path, "entries": out}


def download_dir():
    """a Letöltések mappa (XDG_DOWNLOAD_DIR), mint a Fájlkezelőben"""
    home = os.path.expanduser("~")
    try:
        with open(os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config"), "user-dirs.dirs"),
                  encoding="utf-8") as f:
            for line in f:
                if line.startswith("XDG_DOWNLOAD_DIR="):
                    v = line.split("=", 1)[1].strip().strip('"')
                    return v.replace("$HOME", home, 1) if v.startswith("$HOME") else v
    except OSError:
        pass
    for n in ("Letöltések", "Downloads"):
        if os.path.isdir(os.path.join(home, n)):
            return os.path.join(home, n)
    return ""


def places():
    """a meghajtóválasztó (Alt+F1 / Alt+F2): Letöltések, Tárhely, a játékok, a saját mappa, pendrive-ok"""
    home = os.path.expanduser("~")
    out = []
    dl = download_dir()
    if dl and os.path.isdir(dl):
        out.append({"key": "L", "name": "Letöltések", "path": dl})
    st = os.path.join(home, "Tárhely")
    if os.path.isdir(st):
        out.append({"key": "T", "name": "Tárhely", "path": st})
    out.append({"key": "J", "name": "DOS-játékok", "path": LIB})
    out.append({"key": "S", "name": "Saját mappa", "path": home})
    media = f"/run/media/{os.environ.get('USER') or os.path.basename(home)}"
    try:
        for n in sorted(os.listdir(media)):
            p = os.path.join(media, n)
            if os.path.ismount(p):
                out.append({"key": "", "name": n + " (cserélhető)", "path": p})
    except OSError:
        pass
    return out


# ---- a játékok ---------------------------------------------------------------------------------

def is_83(name):
    """DOS-név (8.3): ezt a DOSBox változtatás nélkül látja"""
    base, _, ext = name.partition(".")
    return bool(base) and len(base) <= 8 and len(ext) <= 3 and "." not in ext \
        and re.fullmatch(r"[A-Za-z0-9_\-~!#$%&'(){}^@`]+", base + ext) is not None


def find_runnables(folder, depth=3):
    """az indítható fájlok (.exe/.com/.bat) a mappához képest, legfeljebb `depth` mélységig"""
    out = []
    folder = os.path.abspath(folder)
    for root, dirs, files in os.walk(folder):
        rel = os.path.relpath(root, folder)
        lvl = 0 if rel == "." else rel.count(os.sep) + 1
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")) if lvl < depth else []
        for f in sorted(files):
            if ext_of(f) in RUNNABLE:
                out.append(f if rel == "." else os.path.join(rel, f))
    return out


def find_cd(folder):
    """CD-kép a játék mappájában (D: meghajtó): .cue előnyben (zenei sávok), különben .iso"""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return ""
    for e in (".cue", ".iso"):
        for n in names:
            if n.lower().endswith(e):
                return n
    return ""


def _stem(p):
    return os.path.splitext(os.path.basename(p))[0].lower()


def guess_exe(folder):
    """a játék indítója: a gyökérben a nem-segédprogram; ha több van, a mappa nevéhez hasonló, aztán a .exe,
    aztán a nagyobb. Nincs ilyen: üres."""
    cands = [r for r in find_runnables(folder) if not NOT_GAME.match(_stem(r))]
    if not cands:
        return ""
    fname = re.sub(r"[^a-z0-9]", "", os.path.basename(os.path.abspath(folder)).lower())

    def score(r):
        st = re.sub(r"[^a-z0-9]", "", _stem(r))
        depth = r.count(os.sep)
        similar = bool(st) and bool(fname) and (fname.startswith(st[:4]) or st.startswith(fname[:4]))
        try:
            size = os.path.getsize(os.path.join(folder, r))
        except OSError:
            size = 0
        order = {".exe": 0, ".com": 1, ".bat": 2}[ext_of(r)]
        return (depth, not similar, order, -size, r.lower())
    return sorted(cands, key=score)[0]


def guess_setup(folder):
    for r in find_runnables(folder, depth=1):
        if os.sep not in r and SETUP.match(_stem(r)):
            return r
    return ""


def read_meta(folder):
    try:
        with open(os.path.join(folder, META), encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def write_meta(folder, meta):
    tmp = os.path.join(folder, META + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(folder, META))


def game_info(folder):
    folder = os.path.abspath(folder)
    m = read_meta(folder)
    exe = m.get("exe") or ""
    if not exe or not os.path.isfile(os.path.join(folder, exe)):
        exe = guess_exe(folder)
    cyc = str(m.get("cycles") or "auto")
    return {"path": folder, "name": os.path.basename(folder), "title": m.get("title") or os.path.basename(folder),
            "exe": exe, "args": str(m.get("args") or ""), "cycles": cyc if cyc in CYCLES else "auto",
            "fullscreen": bool(m.get("fullscreen", True)), "setup": guess_setup(folder), "cd": find_cd(folder),
            "runnables": find_runnables(folder), "played": m.get("played", 0)}


def games(lib=None):
    """a könyvtár játékai cím szerint"""
    lib = lib or LIB
    out = []
    try:
        names = os.listdir(lib)
    except OSError:
        return out
    for n in names:
        p = os.path.join(lib, n)
        if n.startswith(".") or not os.path.isdir(p):
            continue
        g = game_info(p)
        out.append({"name": n, "path": p, "title": g["title"], "exe": g["exe"], "kind": "game" if g["exe"] else "nogame",
                    "played": g["played"]})
    out.sort(key=lambda g: g["title"].lower())
    return out


def save_settings(folder, title, exe, args, cycles, fullscreen):
    m = read_meta(folder)
    m.update({"title": title.strip() or os.path.basename(folder), "exe": exe, "args": args.strip(),
              "cycles": cycles if cycles in CYCLES else "auto", "fullscreen": bool(fullscreen)})
    write_meta(folder, m)


# ---- telepítés ---------------------------------------------------------------------------------

def sevenzip():
    return shutil.which("7z") or shutil.which("7zz") or ""


def _safe_member(dest, name):
    p = os.path.realpath(os.path.join(dest, name))
    return p == os.path.realpath(dest) or p.startswith(os.path.realpath(dest) + os.sep)


def extract(archive, dest):
    """kicsomagolás a `dest` mappába; a tömörítvényen kívülre mutató tagokat kihagyja"""
    e = ext_of(archive)
    if e == ".zip":
        with zipfile.ZipFile(archive) as z:
            for i in z.infolist():
                if not _safe_member(dest, i.filename):
                    continue
                z.extract(i, dest)
    elif e in (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz"):
        with tarfile.open(archive) as t:
            members = [m for m in t.getmembers() if (m.isfile() or m.isdir()) and _safe_member(dest, m.name)]
            t.extractall(dest, members=members)
    elif e in (".7z", ".rar"):
        z = sevenzip()
        if not z:
            raise DosError("a 7z nincs a gépen")
        r = subprocess.run([z, "x", "-y", "-bso0", "-bsp0", "-o" + dest, archive], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, errors="replace")
        if r.returncode != 0:
            raise DosError("a kicsomagolás nem sikerült" + (" (RAR: a 7z ezt nem ismeri)" if e == ".rar" else "")
                           + ": " + (r.stderr or r.stdout).strip()[-200:])
    else:
        raise DosError(f"ismeretlen tömörítvény: {os.path.basename(archive)}")


def _unique(lib, name):
    name = re.sub(r"[/\x00]", "_", name).strip() or "jatek"
    cand, n = name, 2
    while os.path.exists(os.path.join(lib, cand)):
        cand, n = f"{name} ({n})", n + 1
    return cand


def install(src, lib=None):
    """játék a könyvtárba: tömörítvény kicsomagolva, mappa átmásolva; egyetlen felső mappa „kibontva”.
    Visszaadja a játék mappáját."""
    lib = lib or LIB
    src = os.path.abspath(src)
    os.makedirs(lib, exist_ok=True)
    if os.path.isdir(src):
        if os.path.realpath(src).startswith(os.path.realpath(lib) + os.sep):
            raise DosError("ez már a játékok között van")
        name = os.path.basename(src.rstrip("/"))
    elif ext_of(src) in ARCHIVES:
        name = os.path.basename(src)[:-len(ext_of(src))]
    else:
        raise DosError("csak tömörítvény (.zip, .7z, .tar.gz) vagy mappa telepíthető")
    tmp = tempfile.mkdtemp(prefix=".telepites-", dir=lib)
    try:
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(tmp, "x"), symlinks=False)
        else:
            extract(src, os.path.join(tmp, "x"))
        root = os.path.join(tmp, "x")
        # egyetlen felső mappa (pl. PRINCE/): annak a tartalma a játék
        while True:
            items = [n for n in os.listdir(root) if not n.startswith("__MACOSX")]
            if len(items) == 1 and os.path.isdir(os.path.join(root, items[0])):
                root = os.path.join(root, items[0])
            else:
                break
        if not find_runnables(root):
            raise DosError("nincs benne indítható DOS-program (.exe, .com, .bat)")
        dest = os.path.join(lib, _unique(lib, name))
        os.rename(root, dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    m = read_meta(dest)
    m.setdefault("title", os.path.basename(dest))
    m.setdefault("exe", guess_exe(dest))
    m.setdefault("installed", time.strftime("%Y-%m-%d"))
    write_meta(dest, m)
    return dest


# ---- DOSBox ------------------------------------------------------------------------------------

def dosbox():
    return os.environ.get("FUSION_DOSBOX") or shutil.which("dosbox") or ""


def _dosq(p):
    return '"' + p.replace('"', "") + '"'


def make_conf(folder, exe, args="", cycles="auto", fullscreen=True, cd=""):
    """a DOSBox beállítása: C: a játék mappája (ha az indító mappáinak neve nem DOS-név, akkor az indító mappája),
    CD-kép D:-ként; a DOS-üzenetek elnyelve, a játékból kilépve a DOSBox bezárul"""
    folder = os.path.abspath(folder)
    parts = exe.replace("\\", "/").split("/")
    mount, sub = folder, parts[:-1]
    if any(not is_83(d) for d in sub):
        mount, sub = os.path.join(folder, *sub), []
    prog = parts[-1]
    call = "call " if ext_of(prog) == ".bat" else ""
    lines = ["@echo off", f"mount c {_dosq(mount)} > nul"]
    if cd:
        t = "iso"
        lines.append(f"imgmount d {_dosq(os.path.join(folder, cd))} -t {t} > nul")
    lines += ["c:", "cls"]
    if sub:
        lines.append("cd \\" + "\\".join(sub))
    lines += [f"{call}{prog}{(' ' + args) if args else ''}", "exit"]
    cyc = cycles if cycles in CYCLES else "auto"
    return f"""# Fúzió DOS-játékok — magától készül indításkor, ne szerkeszd (a beállítás: F4 a játékon)
[sdl]
fullscreen={'true' if fullscreen else 'false'}
fullresolution=desktop
windowresolution=1280x960
output=opengl
autolock=true
waitonerror=false

[dosbox]
machine=svga_s3
memsize=16

[render]
aspect=true
scaler=normal2x

[cpu]
core=auto
cputype=auto
cycles={cyc}

[mixer]
rate=44100
blocksize=1024
prebuffer=25

[sblaster]
sbtype=sb16
irq=7
dma=1
hdma=5

[gus]
gus=false

[speaker]
pcspeaker=true

[dos]
xms=true
ems=true
umb=true
keyboardlayout=auto

[autoexec]
""" + "\n".join(lines) + "\n"


def launch(target, setup=False, wait=False):
    """egy játék (könyvtárbeli mappa) vagy egy indítható fájl futtatása; setup=True: a hangbeállító / telepítő.
    Visszaadja a futó folyamatot (wait=True: a kilépési kódot)."""
    target = os.path.abspath(target)
    db = dosbox()
    if not db:
        raise DosError("a DOSBox nincs a gépen")
    if os.path.isdir(target):
        g = game_info(target)
        exe = g["setup"] if setup else g["exe"]
        if not exe:
            raise DosError("nincs beállító program (SETUP, SOUND…)" if setup else
                           "nincs indító: F4 → válaszd ki, melyik program indítja a játékot")
        folder, args, cyc, fs, cd = target, ("" if setup else g["args"]), g["cycles"], g["fullscreen"], g["cd"]
        if not setup:
            m = read_meta(target)
            m["played"] = int(time.time())
            try:
                write_meta(target, m)
            except OSError:
                pass
        if setup:
            fs = False
    elif os.path.isfile(target) and ext_of(target) in RUNNABLE:
        folder, exe, args, cyc, fs, cd = os.path.dirname(target), os.path.basename(target), "", "auto", True, ""
    else:
        raise DosError("ez nem DOS-program: " + os.path.basename(target))
    os.makedirs(STATE_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    conf = os.path.join(STATE_DIR, "dosbox-futas.conf")
    with open(conf, "w", encoding="utf-8") as f:
        f.write(make_conf(folder, exe, args, cyc, fs, cd))
    log = open(os.path.join(LOG_DIR, "dosbox.log"), "w")
    env = dict(os.environ)
    p = subprocess.Popen([db, "-conf", conf, "-exit"], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         cwd=folder, env=env, start_new_session=True)
    log.close()
    if wait:
        return p.wait()
    return p


# ---- a felület háttere -------------------------------------------------------------------------

def make_backend():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class Backend(QObject):
        message = pyqtSignal(str, bool)
        changed = pyqtSignal()              # a játékok listája változott
        runningChanged = pyqtSignal()
        installDone = pyqtSignal(bool, str, str)

        def __init__(self):
            super().__init__()
            self._proc = None
            self._title = ""
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._poll)

        def _poll(self):
            if self._proc is not None and self._proc.poll() is not None:
                rc = self._proc.returncode
                self._proc = None
                self._timer.stop()
                self.runningChanged.emit()
                self.changed.emit()
                self.message.emit(f"{self._title}: kilépett" + ("" if rc == 0 else f" (DOSBox-hiba {rc}, napló: "
                                  + os.path.join(LOG_DIR, "dosbox.log") + ")"), rc != 0)

        @pyqtProperty(bool, notify=runningChanged)
        def running(self):
            return self._proc is not None

        @pyqtProperty(str, notify=runningChanged)
        def runningTitle(self):
            return self._title if self._proc is not None else ""

        @pyqtProperty(str, constant=True)
        def library(self):
            return LIB

        @pyqtProperty(bool, constant=True)
        def hasDosbox(self):
            return bool(dosbox())

        @pyqtSlot(str, result="QVariant")
        def listDir(self, path):
            try:
                return list_dir(path)
            except DosError as e:
                self.message.emit(str(e), True)
                return list_dir(os.path.expanduser("~"))

        @pyqtSlot(result="QVariant")
        def games(self):
            os.makedirs(LIB, exist_ok=True)
            return games()

        @pyqtSlot(result="QVariant")
        def places(self):
            return places()

        @pyqtSlot(str, result="QVariant")
        def gameInfo(self, path):
            return game_info(path)

        @pyqtSlot(str, str, str, str, str, bool, result=str)
        def saveSettings(self, path, title, exe, args, cycles, fullscreen):
            try:
                save_settings(path, title, exe, args, cycles, fullscreen)
            except OSError as e:
                return e.strerror or str(e)
            self.changed.emit()
            return ""

        @pyqtSlot(str, bool)
        def run(self, path, setup):
            if self._proc is not None:
                self.message.emit(f"Már fut: {self._title} — előbb lépj ki belőle (vagy Ctrl+F9)", True)
                return
            try:
                self._proc = launch(path, setup=setup)
            except (DosError, OSError) as e:
                self.message.emit(str(e), True)
                return
            self._title = game_info(path)["title"] if os.path.isdir(path) else os.path.basename(path)
            self._timer.start(500)
            self.runningChanged.emit()
            self.message.emit(f"Fut: {self._title}{' (beállító)' if setup else ''} — Alt+Enter: ablak / teljes "
                              "képernyő, Ctrl+F10: egér elengedése, Ctrl+F9: azonnali kilépés", False)

        @pyqtSlot(str)
        def install(self, path):
            def work():
                try:
                    dest = install(path)
                    self.installDone.emit(True, f"Telepítve: {os.path.basename(dest)}"
                                          + ("" if game_info(dest)["exe"] else " — nincs indító, F4: válaszd ki"), dest)
                except (DosError, OSError, zipfile.BadZipFile, tarfile.TarError) as e:
                    self.installDone.emit(False, f"{os.path.basename(path)}: {e}", "")
            threading.Thread(target=work, daemon=True).start()

        @pyqtSlot(str, result=str)
        def remove(self, path):
            path = os.path.abspath(path)
            if not os.path.realpath(path).startswith(os.path.realpath(LIB) + os.sep):
                return "csak a DOS-játékok közül törölhető"
            try:
                import fusion_trash
                fusion_trash.trash(path)
            except Exception as e:          # noqa: BLE001 — a lomtár bármilyen hibáját kiírjuk
                return str(e)
            self.changed.emit()
            return ""

        @pyqtSlot(str)
        def openFolder(self, path):
            subprocess.Popen(["fusion-files", path], start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return Backend()


# ---- önteszt -----------------------------------------------------------------------------------

def selftest(work):
    global LIB, STATE_DIR, LOG_DIR
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        print(f"FUSION-DOS: {name} {'ok' if cond else 'HIBA'}{(' ' + extra) if extra else ''}", flush=True)
        ok = ok and bool(cond)

    work = os.path.abspath(work)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    LIB = os.path.join(work, "DOS-játékok")
    STATE_DIR, LOG_DIR = os.path.join(work, "state"), os.path.join(work, "log")
    dl = os.path.join(work, "Letöltések")
    os.makedirs(dl)
    # egy „játék” zipben, egyetlen felső mappával: a valódi indító, egy telepítő, egy segédprogram
    com = bytes.fromhex("b8004ccd21")              # mov ax,4c00h / int 21h: kilép
    zp = os.path.join(dl, "Prince of Persia.zip")
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr("PRINCE/PRINCE.EXE", com * 400)
        z.writestr("PRINCE/INSTALL.EXE", com)
        z.writestr("PRINCE/DOS4GW.EXE", com * 900)
        z.writestr("PRINCE/README.TXT", "x")
        z.writestr("../kivul.txt", "nem kerülhet a mappán kívülre")
    check("KIND", kind_of(zp, os.path.basename(zp)) == "archive" and ext_of("a.TAR.GZ") == ".tar.gz")
    g = install(zp, LIB)
    info = game_info(g)
    check("INSTALL", os.path.basename(g) == "Prince of Persia" and os.path.isfile(os.path.join(g, "PRINCE.EXE"))
          and not os.path.exists(os.path.join(work, "kivul.txt")), g)
    check("GUESS", info["exe"] == "PRINCE.EXE" and info["setup"] == "INSTALL.EXE", f"exe={info['exe']} setup={info['setup']}")
    g2 = install(zp, LIB)
    check("UNIQUE", os.path.basename(g2) == "Prince of Persia (2)")
    # mappa telepítése, .bat indítóval, hosszú nevű almappában
    src = os.path.join(dl, "Keen")
    os.makedirs(os.path.join(src, "Hosszu mappa neve"))
    with open(os.path.join(src, "OLVASSEL.TXT"), "w") as f:      # a gyökérben is van fájl: nem bontjuk ki
        f.write("x")
    with open(os.path.join(src, "Hosszu mappa neve", "KEEN.BAT"), "w") as f:
        f.write("@echo off\r\necho FUTOTT> FUTOTT.TXT\r\n")
    g3 = install(src, LIB)
    i3 = game_info(g3)
    check("FOLDER", i3["exe"] == os.path.join("Hosszu mappa neve", "KEEN.BAT"), i3["exe"])
    conf = make_conf(g3, i3["exe"], fullscreen=False)
    check("CONF", f'mount c "{os.path.join(g3, "Hosszu mappa neve")}" > nul' in conf and "call KEEN.BAT" in conf
          and "fullscreen=false" in conf and conf.rstrip().endswith("exit"))
    conf2 = make_conf(g, "GAMES/PRINCE.EXE", "-x", "max", True, "game.cue")
    check("CONF83", "cd \\GAMES" in conf2 and "PRINCE.EXE -x" in conf2 and "cycles=max" in conf2
          and 'imgmount d "' in conf2)
    save_settings(g, "Perzsa herceg", "PRINCE.EXE", "", "max", False)
    lst = games(LIB)
    check("LIBRARY", [x["title"] for x in lst] == ["Keen", "Perzsa herceg", "Prince of Persia (2)"],
          ",".join(x["title"] for x in lst))
    check("LISTDIR", [e["name"] for e in list_dir(dl)["entries"]] == ["..", "Keen", "Prince of Persia.zip"])
    try:
        install(os.path.join(dl, "Keen", "Hosszu mappa neve", "KEEN.BAT"), LIB)
        check("BADSRC", False)
    except DosError:
        check("BADSRC", True)
    # valódi futtatás DOSBoxszal, ablak és hang nélkül: a .bat lefut, a DOSBox magától kilép
    if dosbox():
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        save_settings(g3, "Keen", i3["exe"], "", "auto", False)
        t0 = time.monotonic()
        p = launch(g3)
        try:
            rc = p.wait(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            rc = "időtúllépés"
        out = os.path.join(g3, "Hosszu mappa neve", "FUTOTT.TXT")
        check("DOSBOX", os.path.exists(out) and rc == 0, f"rc={rc} {time.monotonic() - t0:.1f}s")
    else:
        print("  DOSBOX: kihagyva (nincs dosbox a gépen)", flush=True)
    # a felület
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import fusion_ui as ui
    app, engine = ui.create_app("fusion-dos", "DOS-játékok", "dos")
    be = make_backend()
    ctx = engine.rootContext()
    ctx.setContextProperty("dos", be)
    ctx.setContextProperty("startRight", dl)
    from PyQt6.QtCore import QUrl
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Dos.qml")))
    check("QML", bool(engine.rootObjects()))
    print(f"FUSION-DOS: RESULT {'ok' if ok else 'HIBA'}", flush=True)
    return 0 if ok else 1


def main():
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        import fusion_ui as ui
        return selftest(args[1] if len(args) > 1 else os.path.join(ui.RUNTIME, "fusion-dos-selftest"))
    if args[:1] == ["--run"] and len(args) > 1:
        try:
            return launch(args[1], wait=True)
        except DosError as e:
            print(f"fusion-dos: {e}", file=sys.stderr)
            return 1
    import fusion_ui as ui
    app, engine = ui.create_app("fusion-dos", "DOS-játékok", "dos")
    be = make_backend()
    os.makedirs(LIB, exist_ok=True)
    st = ui.load_json(os.path.join(STATE_DIR, "felulet.json"), {})
    right = ""
    if args:
        p = os.path.abspath(os.path.expanduser(args[0]))
        right = p if os.path.isdir(p) else os.path.dirname(p)
    if not right or not os.path.isdir(right):
        right = st.get("right") or download_dir() or os.path.expanduser("~")
        if not os.path.isdir(right):
            right = os.path.expanduser("~")
    ctx = engine.rootContext()
    ctx.setContextProperty("dos", be)
    ctx.setContextProperty("startRight", right)
    root = ui.load(engine, os.path.join(HERE, "qml", "Dos.qml"))

    def save():
        ui.save_json(os.path.join(STATE_DIR, "felulet.json"), {"right": root.property("rightPath")})
    app.aboutToQuit.connect(save)
    app._keep = [be]
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
