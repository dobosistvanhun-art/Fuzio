#!/usr/bin/python3
"""Fúzió — Fúzió Shell: a Fúzió Desktop felső sávja, dokkja, indítója és értesítései (Qt Quick)

Egy folyamat, több ablak (0.0.87 óta COSMIC-szerű elrendezés; X11 + JWM marad):
  Felső sáv      a képernyő tetején (dock, 34 px foglalás): asztalok, Programok, óra (középen), eszközök, Wi-Fi,
                 hang, értesítések, kikapcsolás — az ablak neve „Fusion Panel”
  Dokk           lent középen lebegő ikonsor (66 px sáv): rögzített kedvencek és a futó programok, programtár gomb
  Indító         Super: középre nyíló kereső (programok, beállítás-oldalak, fájlok) — az ablak neve „Fusion Start”
  Programtár     Super+A (vagy a dokk / a felső sáv gombja): az összes program rácsban, csoportonként
  Áttekintő      Super+W: az asztalok kicsinyített képe, ablakok áthúzása másik asztalra
  Értesítések    buborék a jobb felső sarokban + értesítésközpont (előzmények)
  Naptár         az órára kattintva

Értesítések: a szabványos org.freedesktop.Notifications D-Bus-szolgáltatás (bármely program
küldhet: fusion-notify, notify-send), és a Shell saját eseményei: eszköz (lézer, nyomtató)
csatlakozott/levált, USB-meghajtó, Wi-Fi-kapcsolat, rendszerfrissítés.

Jelzések: SIGUSR1 = indító nyitása/zárása (fusion-shell menu, Super / Alt+F1);
          SIGUSR2 = vágólap-előzmények (fusion-shell clip, Ctrl+Alt+V; 0.0.55);
          SIGRTMIN+1 = programtár (fusion-shell library, Super+A); SIGRTMIN+2 = áttekintő (fusion-shell overview, Super+W).
Állapot a tesztekhez: $XDG_RUNTIME_DIR/fusion-shell.state (JSON).
"""
import array
import glob
import hashlib
import json
import os
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "lib"))
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

import fusion_ui as ui  # noqa: E402  (a környezeti változókat a Qt betöltése előtt állítja)
import fusion  # noqa: E402
import fusion_apps  # noqa: E402
import fusion_net  # noqa: E402
import fusion_sound  # noqa: E402
from fusion.x11 import DOCK_HEIGHT, TOPBAR_HEIGHT, X11  # noqa: E402
from fusion import devices as fdev  # noqa: E402
from fusion import filesearch  # noqa: E402
from dashboard import Dashboard  # noqa: E402
from snap import Snapper  # noqa: E402
from screensaver import ScreenGuard  # noqa: E402
from fusion import screen as fscreen  # noqa: E402

from PyQt6.QtCore import (QObject, Qt, QTimer, QUrl, pyqtClassInfo, pyqtProperty,  # noqa: E402
                          pyqtSignal, pyqtSlot)
from PyQt6.QtDBus import QDBusAbstractAdaptor, QDBusConnection, QDBusMessage  # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QSurfaceFormat  # noqa: E402
from PyQt6.QtQuick import QQuickView  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
QML = os.path.join(HERE, "qml")
MENU_W, MENU_H = 640, 470            # indító (középen)
DOCK_H = 64                          # a dokk ablaka (a 78 px-es sávban lebeg; 0.0.88: nagyobb)
POWER_W, POWER_H = 290, 262
THUMB_W = 480                        # az áttekintő asztalképeinek szélessége
DOCK_FILE = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "fusion", "dock.json")
DOCK_DEFAULT = ["files", "terminal", "prog-lightburn", "laser", "settings"]
CENTER_W, CENTER_H = 400, 520
CAL_W, CAL_H = 300, 300
SOUND_W, SOUND_H = 340, 300
CLIP_W, CLIP_H = 560, 440
TOAST_W = 380
STATE_FILE = os.path.join(ui.RUNTIME, "fusion-shell.state")
MEDIA_DIR = fusion.MEDIA
HU_DAYS = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
HU_MONTHS = ["jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."]
TILE_ALIAS = {"drive-usb": "usb", "download": "settings", "power": "settings", "bell": "app", "dialog-information": "app"}
CLASS_ICONS = {"xterm": "terminal", "lxterminal": "terminal", "fusion-files": "files", "fusion-settings": "settings",
               "fusion-web": "web", "lightburn.exe": "laser"}
# a dokk csoportosításához: ablakosztály → program (ha a Fúzió-programok exec-sora nem árulja el)
CLASS_APPS = {"xterm": "terminal", "lxterminal": "terminal", "lightburn.exe": "prog-lightburn"}


# ---------------------------------------------------------------------------
# D-Bus: org.freedesktop.Notifications (Desktop Notifications Specification 1.2)
# ---------------------------------------------------------------------------
INTROSPECT = """
<interface name="org.freedesktop.Notifications">
  <method name="GetCapabilities"><arg direction="out" type="as"/></method>
  <method name="Notify">
    <arg direction="in" type="s" name="app_name"/><arg direction="in" type="u" name="replaces_id"/>
    <arg direction="in" type="s" name="app_icon"/><arg direction="in" type="s" name="summary"/>
    <arg direction="in" type="s" name="body"/><arg direction="in" type="as" name="actions"/>
    <arg direction="in" type="a{sv}" name="hints"/><arg direction="in" type="i" name="expire_timeout"/>
    <arg direction="out" type="u"/>
  </method>
  <method name="CloseNotification"><arg direction="in" type="u" name="id"/></method>
  <method name="GetServerInformation">
    <arg direction="out" type="s" name="name"/><arg direction="out" type="s" name="vendor"/>
    <arg direction="out" type="s" name="version"/><arg direction="out" type="s" name="spec_version"/>
  </method>
  <signal name="NotificationClosed"><arg type="u" name="id"/><arg type="u" name="reason"/></signal>
  <signal name="ActionInvoked"><arg type="u" name="id"/><arg type="s" name="action_key"/></signal>
</interface>
"""


@pyqtClassInfo("D-Bus Interface", "org.freedesktop.Notifications")
@pyqtClassInfo("D-Bus Introspection", INTROSPECT)
class NotifyAdaptor(QDBusAbstractAdaptor):
    NotificationClosed = pyqtSignal("uint", "uint")
    ActionInvoked = pyqtSignal("uint", str)

    def __init__(self, parent, shell):
        super().__init__(parent)
        self.shell = shell
        self.setAutoRelaySignals(True)

    @pyqtSlot(result="QStringList")
    def GetCapabilities(self):
        return ["body", "actions", "persistence"]

    @pyqtSlot(str, "uint", str, str, str, "QStringList", "QVariantMap", int, result="uint")
    def Notify(self, app, replaces, icon, summary, body, actions, hints, timeout):
        urg = 1
        try:
            u = hints.get("urgency")
            urg = int(u) if u is not None else 1
        except (TypeError, ValueError):
            pass
        return self.shell.add_notification(app, int(replaces), icon, summary, body, list(actions), urg, timeout)

    @pyqtSlot("uint")
    def CloseNotification(self, nid):
        self.shell.close_notification(int(nid), 3)

    @pyqtSlot(QDBusMessage)
    def GetServerInformation(self, msg):
        # négy kimenő érték: késleltetett válasz a D-Bus-üzenetre
        msg.setDelayedReply(True)
        QDBusConnection.sessionBus().send(msg.createReply(["Fúzió Shell", "Fúzió", "1.0", "1.2"]))

# Wi-Fi: ennyi másodpercen belüli visszakapcsolódásról nincs értesítés (csak napló) — 0.0.40
WIFI_DROP_GRACE = 30


class NotifyObject(QObject):
    pass


# ---------------------------------------------------------------------------
# a Shell háttérrésze (a QML ezt látja: "shell")
# ---------------------------------------------------------------------------
class Shell(QObject):
    windowsChanged = pyqtSignal()
    desktopChanged = pyqtSignal()
    clipsChanged = pyqtSignal()
    clockChanged = pyqtSignal()
    wifiChanged = pyqtSignal()
    devicesChanged = pyqtSignal()
    notificationsChanged = pyqtSignal()
    toastsChanged = pyqtSignal()
    menuOpenChanged = pyqtSignal()
    overlayChanged = pyqtSignal()
    dockChanged = pyqtSignal()
    thumbsChanged = pyqtSignal()
    dockMenuChanged = pyqtSignal()
    appsChanged = pyqtSignal()
    popupChanged = pyqtSignal()
    soundChanged = pyqtSignal()
    _soundReady = pyqtSignal("QVariant")     # a figyelő szálból a fő szálra

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.x = X11()
        self._windows = []
        self._desk = (0, 1)          # (aktuális asztal, asztalok száma) — 0.0.54
        self._clips = []             # vágólap-előzmények (0.0.55): csak a memóriában, legújabb elöl
        self._clip_own = None        # amit a Shell maga tett a vágólapra (ne kerüljön újra elöl)
        self._findex, self._findex_at, self._findex_busy = [], 0.0, False    # fájlkereső (0.0.55)
        self._clock = {"time": "", "date": "", "year": 0, "month": 0, "day": 0}
        self._wifi = {"state": "?", "ssid": "", "ok": False}
        self._core_net = False          # 0.0.95: a Wi-Fi a Fusion Core jelzéseiből (start_core_net)
        self._core_dev = False          # 0.0.96: az eszközök és a meghajtók a Fusion Core jelzéseiből (start_core_dev)
        self._core_gfx = False          # 0.0.100: a kijelzők a Fusion Core jelzéseiből (start_core_gfx)
        self._core_proc_sub = False     # 0.0.101: feliratkozva a Core Process mérésére (amíg az irányítópult be van kapcsolva)
        self._core_proc_props = {}
        self._core_gfx_props = {}
        self._devices = []           # [{"role","name","dev","present"}]
        self._media = []             # [{"name","path"}]
        self._notes = []             # értesítésközpont (legújabb elöl)
        self._toasts = []            # éppen látható buborékok
        self._next_id = 1
        self._menu_open = False
        self._overlay = ""           # "menu" | "library" | "overview" | "" (0.0.87)
        self._overlay_at = 0.0
        self._dock = []
        self._pins = self._load_pins()
        self._thumbs = {}            # asztal → képfájl (az áttekintőhöz)
        self._dock_menu = {}         # a dokk jobb gombos menüjének programja
        self._popup = ""             # "center" | "calendar" | ""
        self._hidden_at = {}
        self._apps = []
        self._icon_cache = {}        # WM_CLASS → (Fúzió-ikon, ikonfájl) a tálcához
        self._icon_tries = {}
        self._programs_mtime = None
        self._lid = ""
        self._sound = {"ok": False, "volume": 0, "mute": False, "sinks": [], "sources": [], "icon": "volume-mute"}
        self._soundReady.connect(self._set_sound)
        self._sound_dirty = threading.Event()
        self._syncing = False
        self._first = True
        self.reload_apps()
        self.dash = Dashboard(lambda icon, title, body="", urg=1: self.local_note(icon, title, body, None, urg))

    # --- tulajdonságok a QML-nek ---
    @pyqtProperty("QVariant", notify=windowsChanged)
    def windows(self):
        return self._windows

    # --- fájlkereső a Start menüben (0.0.55): a fájlnevek indexe a háttérben épül, 10 percenként frissül ---
    def refresh_file_index(self, force=False):
        if self._findex_busy or (not force and time.monotonic() - self._findex_at < 600):
            return
        self._findex_busy = True

        def work():
            try:
                self._findex = filesearch.build()
            except Exception:
                pass
            self._findex_at = time.monotonic()
            self._findex_busy = False
        threading.Thread(target=work, daemon=True).start()

    @pyqtSlot(str, result="QVariant")
    def searchFiles(self, q):
        self.refresh_file_index()
        try:
            res = filesearch.search(self._findex, q)
        except Exception:
            return []
        kinds = {".png": "file-image", ".jpg": "file-image", ".jpeg": "file-image", ".svg": "file-image", ".gif": "file-image",
                 ".webp": "file-image", ".txt": "file-text", ".md": "file-text", ".pdf": "file-text", ".gcode": "file-code",
                 ".py": "file-code", ".js": "file-code", ".sh": "file-code", ".zip": "file-archive", ".gz": "file-archive",
                 ".xz": "file-archive", ".tar": "file-archive", ".exe": "file-exe", ".msi": "file-exe"}
        for r in res:
            ic = "folder" if r["dir"] else kinds.get(os.path.splitext(r["name"])[1].lower(), "file")
            r.update({"id": "file:" + r["path"], "desc": ("Mappa" if r["dir"] else "Fájl") + "  ·  " + r["folder"],
                      "iconFile": os.path.join(ui.ICON_DIR, ic + ".svg"), "installed": True, "isFile": True, "search_only": True})
        return res

    @pyqtSlot(str)
    def openPath(self, path):
        """találat megnyitása: mappa → Fájlkezelő; fájl → a társított program (Programkezelő), különben a
        Fájlkezelő a fájl mappájával"""
        self.hideMenu()
        if os.path.isdir(path):
            ui.spawn(["fusion-files", path])
            return
        try:
            import fusion_programs as fp
            progs = fp.assoc(path, False)
        except Exception:
            progs = []
        if progs:
            ui.spawn(["fusion-run", progs[0][0], path])
        else:
            ui.spawn(["fusion-files", os.path.dirname(path)])

    # --- vágólap-előzmények (0.0.55) ---
    CLIP_MAX, CLIP_LEN = 25, 200000

    def watch_clipboard(self):
        cb = self.app.clipboard()
        cb.dataChanged.connect(self._clip_changed)

    def _clip_changed(self):
        try:
            t = self.app.clipboard().text()
        except Exception:
            return
        if not t or not t.strip() or len(t) > self.CLIP_LEN:
            return
        if t == self._clip_own:
            self._clip_own = None
            return
        self._clips = [t] + [c for c in self._clips if c != t]
        del self._clips[self.CLIP_MAX:]
        self.clipsChanged.emit()
        self.write_state()

    @pyqtProperty("QVariant", notify=clipsChanged)
    def clips(self):
        return [{"text": c, "short": " ".join(c.split())[:160], "lines": c.count("\n") + 1, "chars": len(c)} for c in self._clips]

    @pyqtSlot(int)
    def pickClip(self, i):
        """a kiválasztott elem újra a vágólapra (és a lista elejére); utána Ctrl+V-vel beilleszthető"""
        if 0 <= i < len(self._clips):
            t = self._clips.pop(i)
            self._clips.insert(0, t)
            self._clip_own = t
            self.app.clipboard().setText(t)
            self.clipsChanged.emit()
        self._hide_popups()

    @pyqtSlot(int)
    def dropClip(self, i):
        if 0 <= i < len(self._clips):
            self._clips.pop(i)
            self.clipsChanged.emit()

    @pyqtSlot()
    def clearClips(self):
        self._clips = []
        self.clipsChanged.emit()

    def toggleClips(self):
        self.togglePopup("clip")

    @pyqtProperty(int, notify=desktopChanged)
    def desktop(self):
        return self._desk[0]

    @pyqtProperty(int, notify=desktopChanged)
    def desktopCount(self):
        return self._desk[1]

    @pyqtSlot(int)
    def setDesktop(self, n):
        if self._overlay != "overview":
            self.grab_desktop()          # az elhagyott asztal képe az áttekintőhöz
        self.x.set_desktop(n)
        QTimer.singleShot(80, self.poll_windows)

    @pyqtSlot(int, int)
    def moveWindowToDesktop(self, wid, n):
        """tálcagomb, jobb gomb: az ablak a másik asztalra kerül (ott marad megnyitva)"""
        self.x.move_to_desktop(wid, n)
        QTimer.singleShot(120, self.poll_windows)

    @pyqtProperty("QVariant", notify=clockChanged)
    def clock(self):
        return self._clock

    @pyqtProperty("QVariant", notify=wifiChanged)
    def wifi(self):
        return self._wifi

    @pyqtProperty("QVariant", notify=devicesChanged)
    def devices(self):
        return self._devices

    @pyqtProperty("QVariant", notify=devicesChanged)
    def media(self):
        return self._media

    @pyqtProperty("QVariant", notify=notificationsChanged)
    def notifications(self):
        return self._notes

    @pyqtProperty(int, notify=notificationsChanged)
    def unread(self):
        return sum(1 for n in self._notes if not n["read"])

    @pyqtProperty("QVariant", notify=toastsChanged)
    def toasts(self):
        return self._toasts

    @pyqtProperty(bool, notify=menuOpenChanged)
    def menuOpen(self):
        return self._menu_open

    @pyqtProperty(str, notify=popupChanged)
    def popup(self):
        return self._popup

    @pyqtProperty(str, notify=overlayChanged)
    def overlay(self):
        return self._overlay

    @pyqtProperty("QVariant", notify=dockChanged)
    def dock(self):
        return self._dock

    @pyqtProperty(int, constant=True)
    def dockBand(self):
        return DOCK_HEIGHT

    @pyqtProperty(int, constant=True)
    def topBand(self):
        return TOPBAR_HEIGHT

    @pyqtProperty("QVariant", notify=dockMenuChanged)
    def dockMenuItem(self):
        return self._dock_menu

    @pyqtProperty("QVariant", notify=thumbsChanged)
    def thumbs(self):
        n = self._desk[1]
        return [self._thumbs.get(i, "") for i in range(n)]

    @pyqtProperty("QVariant", notify=soundChanged)
    def sound(self):
        return self._sound

    # --- hang: a kiszolgáló eseményeire (pactl subscribe) frissül, nem lekérdezéssel ---
    def start_sound(self):
        def refresher():
            while True:
                self._sound_dirty.wait()
                time.sleep(0.08)           # egy hangerő-húzás sok eseménye → egy frissítés
                self._sound_dirty.clear()
                try:
                    st = fusion_sound.state()
                except Exception as e:
                    st = {"ok": False, "error": str(e), "sinks": [], "sources": [], "volume": 0, "mute": False}
                st["icon"] = fusion_sound.icon_for(st)
                self._soundReady.emit(st)

        def watcher():
            while True:
                self._sound_dirty.set()
                try:
                    p = subprocess.Popen(["pactl", "subscribe"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         text=True, errors="replace", env=fusion_sound.ENV)
                    for line in p.stdout:
                        if " on sink" in line or " on source" in line or " on server" in line or " on card" in line:
                            self._sound_dirty.set()
                    p.wait()
                except OSError:
                    pass
                time.sleep(3)              # a kiszolgáló még nem fut / újraindult
        threading.Thread(target=refresher, daemon=True).start()
        threading.Thread(target=watcher, daemon=True).start()

    def _set_sound(self, st):
        if st != self._sound:
            self._sound = st
            self.soundChanged.emit()
            self.write_state()

    def _sound_do(self, fn, *args):
        threading.Thread(target=lambda: (fn(*args), self._sound_dirty.set()), daemon=True).start()

    @pyqtSlot(int)
    def soundStep(self, d):
        self._sound_do(fusion_sound.step, d)

    @pyqtSlot(int)
    def soundSet(self, v):
        self._sound_do(fusion_sound.set_volume, v)

    @pyqtSlot()
    def soundToggleMute(self):
        self._sound_do(fusion_sound.toggle_mute)

    @pyqtSlot(str)
    def soundSetSink(self, name):
        self._sound_do(fusion_sound.set_default, name)

    @pyqtSlot(int)
    def micSet(self, v):
        self._sound_do(fusion_sound.set_volume, v, True)

    @pyqtSlot()
    def micToggleMute(self):
        self._sound_do(fusion_sound.toggle_mute, True)

    @pyqtSlot()
    def soundTest(self):
        self._sound_do(fusion_sound.test_sound)

    @pyqtProperty("QVariant", notify=appsChanged)
    def apps(self):
        return self._apps

    @pyqtProperty("QVariant", notify=appsChanged)
    def groups(self):
        return fusion_apps.groups(self._apps)

    @pyqtProperty("QVariant", constant=True)
    def allGroups(self):
        return [{"id": g, "name": n, "icon": i} for g, n, i in fusion_apps.GROUPS]

    @pyqtSlot(str, str)
    def setAppGroup(self, app_id, group):
        """kézi csoport a Start menüben (üres: az automatikus)"""
        fusion_apps.set_group(app_id, group)
        self.reload_apps()

    @pyqtProperty(str, constant=True)
    def version(self):
        return ui.fusion_version()

    @pyqtProperty(str, constant=True)
    def user(self):
        return os.environ.get("USER") or "fusion"

    # --- ablakok ---
    def build_windows(self):
        sw, sh = self.x.screen_size()
        self.sw, self.sh = sw, sh
        ctx = [("shell", self), ("dash", self.dash)]

        glass = bool(ui.style_props().get("glass"))      # 0.0.88: áttetsző ablakok, ha a kompozitor fut

        def view(qml, title, flags, see_through=True):
            v = QQuickView()
            if glass and see_through:
                # a nézet saját formátumából indulunk: egy üres QSurfaceFormat-ból a mélységpuffer kimaradna, és a
                # Qt Quick az átlátszó elemeket a tömörek (pl. képek) FÖLÉ rajzolná
                fmt = v.format()
                fmt.setAlphaBufferSize(8)
                fmt.setDepthBufferSize(max(24, fmt.depthBufferSize()))
                fmt.setStencilBufferSize(max(8, fmt.stencilBufferSize()))
                v.setFormat(fmt)
            for k, o in ctx:
                v.rootContext().setContextProperty(k, o)
            v.rootContext().setContextProperty("fusionIconDir", QUrl.fromLocalFile(ui.ICON_DIR + "/").toString())
            ui.set_style(v.rootContext())
            v.engine().addImportPath(ui.QML_DIR)
            v.setTitle(title)
            v.setFlags(flags)
            v.setColor(QColor(0, 0, 0, 0) if glass and see_through else QColor("#11161c"))   # nincs fehér villanás / rés
            v.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
            v.setSource(QUrl.fromLocalFile(os.path.join(QML, qml)))
            if v.status() == QQuickView.Status.Error:
                sys.exit("fusion-shell: " + "; ".join(e.toString() for e in v.errors()))
            return v

        F = Qt.WindowType
        top, bot = TOPBAR_HEIGHT, DOCK_HEIGHT
        # irányítópult: asztal típusú ablak a felső sáv alatt a képernyő aljáig (a dokk mögötti sáv is az ő háttere),
        # minden más ablak alatt; a tartalma a dokk sávja fölött marad (shell.dockBand)
        # 0.0.88: az egész képernyőn (a háttérkép az áttetsző felső sáv és dokk mögé is kell), mindig látszik; a
        # kártyák csak bekapcsolt irányítópultnál (dash.on)
        self.desk = view("Desktop.qml", "Fusion Irányítópult", F.FramelessWindowHint | F.WindowStaysOnBottomHint,
                         see_through=False)
        self.desk.setGeometry(0, 0, sw, sh)
        self.x.setup_desktop(int(self.desk.winId()))
        self.dash.tick_slow()
        self.desk.show()
        bar = F.FramelessWindowHint | F.WindowStaysOnTopHint | F.WindowDoesNotAcceptFocus
        # felső sáv (a neve a tesztek és a kompozitor szabályai miatt „Fusion Panel” maradt)
        self.panel = view("TopBar.qml", "Fusion Panel", bar)
        self.panel.setGeometry(0, 0, sw, top)
        self.x.setup_panel(int(self.panel.winId()), top, "top")
        # dokk: lent középen lebeg. 0.0.89: alapból („auto”) nem foglal helyet — a nagyított / teljes képernyős ablak a
        # képernyő aljáig ér, a dokk elbújik, ha egy ablak rálóg, és előjön, ha az egér a képernyő aljához ér;
        # „fixed”: a sávot teljes szélességben foglalja (a nagyított ablak sem lóg alá) — Beállítások → Asztal
        self.dock_auto = ui.style_props().get("dock", "auto") != "fixed"
        self._dock_shown_at = 0.0
        self.dockv = view("Dock.qml", "Fusion Dock", bar)
        self.dockv.rootObject().implicitWidthChanged.connect(self._place_dock)
        self._place_dock()
        self.x.setup_panel(int(self.dockv.winId()), bot, "bottom", reserve=not self.dock_auto)

        pop = F.FramelessWindowHint | F.WindowStaysOnTopHint
        # indító: középen, a felső harmadban (Super)
        self.menu = view("Launcher.qml", "Fusion Start", pop)
        self.menu.setGeometry((sw - MENU_W) // 2, top + max(20, (sh - top - bot - MENU_H) // 4), MENU_W, MENU_H)
        self.x.setup_floating(int(self.menu.winId()), "dialog")
        self.menu.activeChanged.connect(lambda: self._focus_lost(self.menu, "menu"))
        # programtár: a képernyő nagy része (Super+A)
        lw, lh = min(1180, sw - 80), min(740, sh - top - bot - 40)
        self.library = view("Library.qml", "Fúzió Programok", pop)
        self.library.setGeometry((sw - lw) // 2, top + (sh - top - bot - lh) // 2, lw, lh)
        self.x.setup_floating(int(self.library.winId()), "dialog")
        self.library.activeChanged.connect(lambda: self._focus_lost(self.library, "library"))
        # áttekintő: az egész képernyő (Super+W)
        self.overview = view("Overview.qml", "Fúzió Asztalok", pop)
        self.overview.setGeometry(0, 0, sw, sh)
        self.x.setup_floating(int(self.overview.winId()), "dialog")
        self.overview.activeChanged.connect(lambda: self._focus_lost(self.overview, "overview"))

        # felugrók a felső sáv alatt
        y0 = top + 6
        self.center = view("NotifyCenter.qml", "Fúzió Értesítések", pop)
        self.center.setGeometry(sw - CENTER_W - 8, y0, CENTER_W, CENTER_H)
        self.x.setup_floating(int(self.center.winId()), "popup")
        self.center.activeChanged.connect(lambda: self._focus_lost(self.center, "center"))

        self.cal = view("Calendar.qml", "Fúzió Naptár", pop)
        self.cal.setGeometry((sw - CAL_W) // 2, y0, CAL_W, CAL_H)
        self.x.setup_floating(int(self.cal.winId()), "popup")
        self.cal.activeChanged.connect(lambda: self._focus_lost(self.cal, "calendar"))

        self.snd = view("SoundPopup.qml", "Fúzió Hang", pop)
        self.snd.setGeometry(sw - SOUND_W - 110, y0, SOUND_W, SOUND_H)
        self.x.setup_floating(int(self.snd.winId()), "popup")
        self.snd.activeChanged.connect(lambda: self._focus_lost(self.snd, "sound"))
        self.snd.rootObject().implicitHeightChanged.connect(self._place_sound)
        self._place_sound()

        self.powerv = view("PowerPopup.qml", "Fúzió Kikapcsolás", pop)
        self.powerv.setGeometry(sw - POWER_W - 8, y0, POWER_W, POWER_H)
        self.x.setup_floating(int(self.powerv.winId()), "popup")
        self.powerv.activeChanged.connect(lambda: self._focus_lost(self.powerv, "power"))

        self.dockmenu = view("DockMenu.qml", "Fúzió Dokk", pop)
        self.dockmenu.setGeometry(0, sh - DOCK_HEIGHT - 200, 260, 200)
        self.x.setup_floating(int(self.dockmenu.winId()), "popup")
        self.dockmenu.activeChanged.connect(lambda: self._focus_lost(self.dockmenu, "dockmenu"))
        self._dockmenu_x = sw // 2
        self.dockmenu.rootObject().implicitHeightChanged.connect(lambda: self._place_dockmenu(self._dockmenu_x))

        # vágólap-előzmények (0.0.55): a képernyő közepén
        self.clipv = view("ClipHistory.qml", "Fúzió Vágólap", pop)
        self.clipv.setGeometry((sw - CLIP_W) // 2, max(top + 20, (sh - CLIP_H) // 2), CLIP_W, CLIP_H)
        self.x.setup_floating(int(self.clipv.winId()), "popup")
        self.clipv.activeChanged.connect(lambda: self._focus_lost(self.clipv, "clip"))

        # buborék: felülíró (override-redirect) ablak — nem veszi el a fókuszt, nincs kerete
        self.toast = view("Toasts.qml", "Fúzió értesítés", see_through=False, flags=F.ToolTip | F.FramelessWindowHint | F.WindowStaysOnTopHint | F.WindowDoesNotAcceptFocus)
        self.toast.rootObject().implicitHeightChanged.connect(self._place_toast)
        self._ready = False
        self.panel.frameSwapped.connect(self._first_frame)
        self.panel.show()
        self.dockv.show()
        self.update_dock()

    # --- a dokk automatikus elrejtése (0.0.89) ---
    def _dock_rect(self):
        sw, sh = self.x.screen_size()
        g = self.dockv.geometry()
        return g.x(), sh - DOCK_HEIGHT, g.width(), DOCK_HEIGHT

    def _dock_covered(self):
        """igaz, ha az aktuális asztal egy látható (nem kis méretre tett) ablaka belelóg a dokk sávjába"""
        dx, dy, dw, dh = self._dock_rect()
        cur = self._desk[0] if self._desk else 0
        for w in self._windows:
            if w.get("hidden") or w.get("desktop") not in (cur, -1):
                continue
            try:
                (fx, fy, fw, fh), _e = self.x.frame(w["id"])
            except Exception:
                continue
            if fx < dx + dw and fx + fw > dx and fy < dy + dh and fy + fh > dy:
                return True
        return False

    def tick_dock(self):
        """kb. 5-ször másodpercenként (csak „auto” módban): elrejtés / előhozás"""
        if not self.dock_auto or not hasattr(self, "dockv"):
            return
        try:
            px, py, _b = self.x.pointer()
        except Exception:
            return
        sw, sh = self.x.screen_size()
        dx, dy, dw, _dh = self._dock_rect()
        now = time.monotonic()
        visible = self.dockv.isVisible()
        if py >= sh - 2:                                               # az egér a képernyő alján: előjön
            want = True
        elif visible and dx - 30 <= px <= dx + dw + 30 and py >= dy - 30:   # amíg az egér rajta / mellette van
            want = True
        elif self._overlay or getattr(self, "dockmenu", None) is not None and self.dockmenu.isVisible():
            want = True
        elif visible and now - self._dock_shown_at < 1.0:              # előjövés után ne villogjon
            want = True
        else:
            want = not self._dock_covered()
        if want and not visible:
            self._dock_shown_at = now
            self.dockv.show()
            self.dockv.raise_()
        elif not want and visible:
            self.dockv.hide()

    @pyqtProperty(bool, constant=True)
    def dockAuto(self):
        return self.dock_auto

    def _place_dock(self):
        sw, sh = self.x.screen_size()
        w = max(120, min(sw - 40, int(self.dockv.rootObject().property("implicitWidth") or 300)))
        self.dockv.setGeometry((sw - w) // 2, sh - DOCK_HEIGHT + (DOCK_HEIGHT - DOCK_H) // 2, w, DOCK_H)

    def _place_sound(self):
        sw, sh = self.x.screen_size()
        h = max(120, int(self.snd.rootObject().property("implicitHeight") or SOUND_H))
        self.snd.setGeometry(sw - SOUND_W - 110, TOPBAR_HEIGHT + 6, SOUND_W, h)

    def _first_frame(self):
        if not self._ready:
            self._ready = True
            try:
                with open(os.path.join(ui.RUNTIME, "fusion-shell.ready"), "w") as f:
                    f.write(f"{time.time():.3f}\n")
            except OSError:
                pass
            self.write_state()

    def _overlay_views(self):
        return {"menu": self.menu, "library": self.library, "overview": self.overview}

    def _focus_lost(self, v, name):
        if not v.isActive() and v.isVisible():
            v.hide()
            self._hidden_at[name] = time.monotonic()
            if name in ("menu", "library", "overview"):
                if self._overlay == name:
                    self._set_overlay("")
            elif self._popup == name:
                self._popup = ""
                self.popupChanged.emit()
            self.write_state()

    def _recent(self, name):
        return time.monotonic() - self._hidden_at.get(name, 0) < 0.35

    def _set_overlay(self, name):
        if self._overlay != name:
            self._overlay = name
            self._overlay_at = time.monotonic()
            self.overlayChanged.emit()
        on = name == "menu"
        if self._menu_open != on:
            self._menu_open = on
            self.menuOpenChanged.emit()

    # --- indító, programtár, áttekintő (egyszerre egy látszik) ---
    @pyqtSlot(str)
    def toggleOverlay(self, name):
        v = self._overlay_views()[name]
        if v.isVisible():
            self.hideMenu()
            self.write_state()
            return
        # Super+A / Super+W: a Super lenyomása (JWM) már megnyitotta az indítót — azt ilyenkor ez váltja
        quick_swap = self._overlay == "menu" and name != "menu" and time.monotonic() - self._overlay_at < 1.5
        if self._recent(name) and not quick_swap:
            return
        covered = bool(self._popup) or any(ov.isVisible() for ov in self._overlay_views().values())
        self._hide_popups()
        for other, ov in self._overlay_views().items():
            if other != name and ov.isVisible():
                ov.hide()
        self._set_overlay(name)
        if name == "overview":
            # az aktuális asztal friss képe — az áttekintő megjelenése előtt; ha más réteg takarta, előbb az tűnjön el
            QTimer.singleShot(180 if covered else 0, lambda: (self.grab_desktop(), self._show_overlay(name)))
            return
        self.reload_apps()
        self._show_overlay(name)

    def _show_overlay(self, name):
        if self._overlay != name:
            return
        v = self._overlay_views()[name]
        v.rootObject().reset()
        v.show(); v.raise_(); v.requestActivate()
        self.write_state()

    @pyqtSlot()
    def toggleMenu(self):
        self.toggleOverlay("menu")

    @pyqtSlot()
    def toggleLibrary(self):
        self.toggleOverlay("library")

    @pyqtSlot()
    def toggleOverview(self):
        self.toggleOverlay("overview")

    @pyqtSlot()
    def hideMenu(self):
        """minden középső réteg (indító, programtár, áttekintő) bezárása"""
        for v in self._overlay_views().values():
            if v.isVisible():
                v.hide()
        self._set_overlay("")
        self.write_state()

    # --- áttekintő: az asztalok képe ---
    def grab_desktop(self):
        """az aktuális asztal kicsinyített képe (az áttekintőben a többi asztalé az utolsó ott-tartózkodáskor készült)"""
        try:
            scr = QGuiApplication.primaryScreen()
            img = scr.grabWindow(0).scaledToWidth(THUMB_W, Qt.TransformationMode.SmoothTransformation)
            d = os.path.join(ui.RUNTIME, "fusion-overview")
            os.makedirs(d, exist_ok=True)
            n = self.x.desktop()[0]
            path = os.path.join(d, f"asztal-{n}.png")
            if img.isNull() or not img.save(path, "PNG"):
                return
            self._thumbs[n] = QUrl.fromLocalFile(path).toString() + f"?{time.time():.3f}"
            self.thumbsChanged.emit()
        except Exception as e:      # a kép hiánya nem hiba: az áttekintő a nevet és az ablakokat így is mutatja
            print(f"fusion-shell: asztalkép: {e}", flush=True)

    def tick_thumbs(self):
        if not self._overlay and not self._popup:
            self.grab_desktop()

    @pyqtSlot(int)
    def overviewPick(self, n):
        """áttekintő: kattintás egy asztalra — oda vált, és bezárul"""
        self.hideMenu()
        self.x.set_desktop(n)
        QTimer.singleShot(80, self.poll_windows)

    @pyqtSlot(int)
    def activateWindow(self, wid):
        self.hideMenu()
        self.x.activate(wid)
        QTimer.singleShot(120, self.poll_windows)

    # --- dokk: rögzített kedvencek + futó programok ---
    def _load_pins(self):
        d = ui.load_json(DOCK_FILE, None)
        if isinstance(d, dict) and isinstance(d.get("pinned"), list):
            return [str(x) for x in d["pinned"] if isinstance(x, str)]
        return list(DOCK_DEFAULT)

    def update_dock(self):
        apps = {a["id"]: a for a in self._apps}
        groups, order = {}, []
        for w in self._windows:
            key = w.get("appId") or ("cls:" + (w.get("cls") or w.get("inst") or str(w["id"])).lower())
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(w)
        out = []
        for pid in self._pins:
            a = apps.get(pid)
            if a is None or (not a.get("installed", True) and pid not in groups):
                continue
            out.append(self._dock_item(pid, a, groups.pop(pid, []), True))
        for key in order:
            if key in groups:
                out.append(self._dock_item(key, apps.get(key), groups[key], False))
        if out != self._dock:
            self._dock = out
            self.dockChanged.emit()
            if self._dock_menu:
                cur = next((d for d in out if d["key"] == self._dock_menu.get("key")), None)
                if cur is not None and cur != self._dock_menu:
                    self._dock_menu = cur
                    self.dockMenuChanged.emit()

    def _dock_item(self, key, app, wins, pinned):
        w0 = wins[0] if wins else {}
        return {"key": key, "appId": app["id"] if app else "", "pinned": pinned,
                "name": (app or {}).get("name") or w0.get("title") or key,
                "icon": (app or {}).get("icon") or w0.get("icon") or "app",
                "iconFile": (app or {}).get("iconFile") or w0.get("iconFile") or "",
                "windows": [{"id": w["id"], "title": w["title"], "active": w["active"], "hidden": w["hidden"],
                             "desktop": w.get("desktop", -1)} for w in wins],
                "active": any(w["active"] and not w["hidden"] for w in wins)}

    @pyqtSlot(str)
    def dockClick(self, key):
        it = next((d for d in self._dock if d["key"] == key), None)
        if it is None:
            return
        wins = it["windows"]
        if not wins:
            if it["appId"]:
                self.launch(it["appId"])
            return
        here = [w for w in wins if w["desktop"] in (-1, self._desk[0])] or wins
        act = next((i for i, w in enumerate(here) if w["active"] and not w["hidden"]), -1)
        if act >= 0 and len(here) == 1:
            self.x.minimize(here[0]["id"])                        # az egyetlen, aktív ablak: kis méretre
        else:
            self.x.activate(here[(act + 1) % len(here)]["id"])     # több ablak: sorban a következő
        QTimer.singleShot(120, self.poll_windows)

    @pyqtSlot(str, bool)
    def dockPin(self, app_id, on):
        pins = [p for p in self._pins if p != app_id]
        if on:
            pins.append(app_id)
        self._pins = pins
        try:
            ui.save_json(DOCK_FILE, {"pinned": pins})
        except OSError:
            pass
        self.update_dock()

    @pyqtSlot(str, int)
    def dockMove(self, app_id, d):
        """rögzített ikon áthelyezése balra (-1) / jobbra (+1)"""
        if app_id not in self._pins:
            return
        i = self._pins.index(app_id)
        j = max(0, min(len(self._pins) - 1, i + d))
        if i != j:
            self._pins.insert(j, self._pins.pop(i))
            try:
                ui.save_json(DOCK_FILE, {"pinned": self._pins})
            except OSError:
                pass
            self.update_dock()

    @pyqtSlot(str, int)
    def dockMenuOpen(self, key, gx):
        """jobb gomb a dokkon: a menü a dokk fölött, az ikon fölé igazítva"""
        it = next((d for d in self._dock if d["key"] == key), None)
        if it is None:
            return
        if self.dockmenu.isVisible() and self._dock_menu.get("key") == key:
            self._hide_popups()
            return
        self._dock_menu = it
        self.dockMenuChanged.emit()
        self._dockmenu_x = gx
        self._place_dockmenu(gx)
        self._hidden_at.pop("dockmenu", None)
        self.togglePopup("dockmenu")

    def _place_dockmenu(self, gx):
        sw, sh = self.x.screen_size()
        h = max(60, int(self.dockmenu.rootObject().property("implicitHeight") or 200))
        w = 280
        self.dockmenu.setGeometry(max(6, min(sw - w - 6, int(gx) - w // 2)), sh - DOCK_HEIGHT - h + 2, w, h)

    @pyqtSlot(str)
    def dockCloseAll(self, key):
        it = next((d for d in self._dock if d["key"] == key), None)
        for w in (it or {}).get("windows", []):
            self.x.close(w["id"])
        QTimer.singleShot(200, self.poll_windows)

    def tick_programs(self):
        """a Programkezelő változásai: új / eltávolított program (a /data/programs mappája), illetve
        kívülről (parancssorból) telepített Flatpak — ez utóbbi előbb leírást kap (sync, külön szálon)"""
        try:
            m = os.stat(fusion_apps.fp.PROGRAMS).st_mtime_ns if fusion_apps.fp else 0
        except OSError:
            m = 0
        if fusion_apps.fp and fusion_apps.fp.changed_outside() and not self._syncing:
            self._syncing = True

            def work():
                try:
                    fusion_apps.fp.sync()
                except Exception:
                    pass
                self._syncing = False
            threading.Thread(target=work, daemon=True).start()
        if m != self._programs_mtime:
            self._programs_mtime = m
            self.reload_apps()

    def reload_apps(self):
        apps = fusion_apps.load()
        if apps != self._apps:
            self._apps = apps
            self._icon_cache = {}
            self._icon_tries = {}
            self.appsChanged.emit()
            if hasattr(self, "dockv"):
                self.update_dock()

    @pyqtSlot(str)
    def launch(self, app_id):
        for a in self._apps:
            if a["id"] == app_id:
                ui.spawn(a["exec"])
                try:
                    fusion_apps.record_launch(app_id)
                except OSError:
                    pass
                break
        self.hideMenu()

    @pyqtSlot(str)
    def run(self, cmd):
        ui.spawn(cmd)
        self.hideMenu()
        self._hide_popups()

    @pyqtSlot()
    def screenOff(self):
        """a kijelző ki (Start menü → Kijelző ki; Ctrl+Alt+K): egérmozdításra / billentyűre visszajön"""
        self.hideMenu()
        self._hide_popups()
        # a menü bezárása és a kattintás felengedése után — különben az egérmozdulat azonnal visszakapcsolná
        QTimer.singleShot(800, lambda: fscreen.off_now(0))

    def tick_screen(self):
        """kijelző kikapcsolása tétlenség után: a beállított idő az X-kiszolgálón, ébren tartás alatt (videó) nem"""
        g = getattr(self, "screen", None)
        if g is None:
            return
        cmds = g.tick()
        st = g.state()
        if cmds or st != getattr(self, "_screen_st", None):
            self._screen_st = st
            if cmds:
                print("fusion-shell: kijelző — xset " + "; xset ".join(" ".join(c) for c in cmds), flush=True)
            self.write_state()

    @pyqtSlot(str)
    def power(self, action):
        self.hideMenu()
        if action == "logout":
            # a munkamenet vége: az ablakkezelő kilép → az X leáll → újra bejelentkezik (automatikus)
            ui.run(["pkill", "-TERM", "-u", str(os.getuid()), "-x", "jwm"])
        elif action in ("reboot", "poweroff"):
            rc, out = ui.admin("power", action)
            if rc != 0:
                self.add_notification("Fúzió", 0, "power", "Nem sikerült: " + action, out.strip()[:200], [], 2, -1)

    # --- felugrók: értesítésközpont, naptár ---
    def _hide_popups(self):
        for name, v in (("center", self.center), ("calendar", self.cal), ("sound", self.snd), ("clip", self.clipv),
                        ("power", self.powerv), ("dockmenu", self.dockmenu)):
            if v.isVisible():
                v.hide()
        if self._popup:
            self._popup = ""
            self.popupChanged.emit()

    @pyqtSlot(str)
    def togglePopup(self, name):
        v = {"center": self.center, "calendar": self.cal, "sound": self.snd, "clip": self.clipv, "power": self.powerv,
             "dockmenu": self.dockmenu}[name]
        if v.isVisible():
            self._hide_popups()
        elif not self._recent(name):
            self._hide_popups()
            self.hideMenu()
            if name in ("calendar", "power"):
                v.rootObject().reset()
            # a felugró ablak idejére a buborékok eltűnnek (az értesítésközpontban úgyis látszanak)
            if self._toasts:
                self._toasts = []
                self.toastsChanged.emit()
                self._show_toast()
            v.show(); v.raise_(); v.requestActivate()
            self._popup = name
            self.popupChanged.emit()
            if name == "center":
                for n in self._notes:
                    n["read"] = True
                self._notes = list(self._notes)
                self.notificationsChanged.emit()
        self.write_state()

    # --- tálca ---
    @pyqtSlot(int)
    def toggleWindow(self, wid):
        self.x.toggle(wid)
        QTimer.singleShot(120, self.poll_windows)

    @pyqtSlot(int)
    def closeWindow(self, wid):
        self.x.close(wid)
        QTimer.singleShot(200, self.poll_windows)

    def poll_windows(self):
        try:
            self.x.pending()
            w = self.x.windows(skip_pids=(os.getpid(),))
            dk = self.x.desktop()
        except Exception:
            return
        if dk != self._desk:
            self._desk = dk
            self.desktopChanged.emit()
            self.write_state()
        for i in w:
            i["icon"], i["iconFile"], i["appId"] = self._icon_for(i)
        if w != self._windows:
            self._windows = w
            self.windowsChanged.emit()
            self.update_dock()
            self.write_state()

    def _icon_for(self, w):
        """a tálcagomb ikonja: a Fusion saját ikonja, a Programkezelőben telepített program ikonja,
        vagy az ablak saját ikonja (_NET_WM_ICON) — osztályonként egyszer keresve"""
        key = (w.get("cls") or "") + "|" + (w.get("inst") or "")
        hit = self._icon_cache.get(key)
        if hit:
            return hit
        hit = self._resolve_icon(w, key)
        tries = self._icon_tries.get(key, 0) + 1
        self._icon_tries[key] = tries
        if hit[:2] != ("app", "") or tries >= 10:      # az ablak ikonja a megjelenés után is jöhet: néhányszor újra
            self._icon_cache[key] = hit
        return hit

    def _resolve_icon(self, w, key):
        """(Fúzió-ikon, ikonfájl, program-azonosító) — a program a dokk csoportosításához (0.0.87)"""
        names = {n.lower() for n in (w.get("cls"), w.get("inst")) if n}
        names |= {n[:-4] for n in names if n.endswith(".exe")}
        app_id = next((CLASS_APPS[n] for n in names if n in CLASS_APPS), "")
        for a in self._apps:
            if a.get("type") == "fusion" and (a.get("exec") or "").split(" ")[0].lower() in names:
                app_id = app_id or a["id"]
                icon = next((CLASS_ICONS[n] for n in names if n in CLASS_ICONS), a.get("icon") or "app")
                return icon, "", app_id
        for n in names:
            if n in CLASS_ICONS:
                return CLASS_ICONS[n], "", app_id
        for a in self._apps:
            if not a.get("installed") or not a.get("pid"):
                continue
            keys = {a["pid"].lower(), (a.get("name") or "").lower()}
            for k in (a.get("keywords") or "").split():
                if "." in k:                              # Flatpak-azonosító: org.mozilla.firefox → firefox
                    keys |= {k.lower(), k.lower().rsplit(".", 1)[-1]}
            if names & keys:
                if a.get("iconFile"):
                    return a.get("icon") or "app", a["iconFile"], a["id"]
                own = self._window_icon(w, key)
                return (a.get("icon") or "app", own or "", a["id"])
        own = self._window_icon(w, key)
        return "app", own or "", app_id

    def _window_icon(self, w, key):
        """az ablak saját ikonja PNG-ként a futásidejű mappában (a QML fájlként tölti be)"""
        try:
            ic = self.x.icon(w["id"], 32)
        except Exception:
            ic = None
        if not ic:
            return ""
        iw, ih, px = ic
        d = os.path.join(ui.RUNTIME, "fusion-winicons")
        path = os.path.join(d, hashlib.sha1(key.encode()).hexdigest()[:16] + ".png")
        try:
            os.makedirs(d, exist_ok=True)
            data = array.array("I", px)
            if sys.byteorder != "little":
                data.byteswap()
            img = QImage(data.tobytes(), iw, ih, iw * 4, QImage.Format.Format_ARGB32).copy()
            if img.isNull() or not img.save(path, "PNG"):
                return ""
        except Exception:
            return ""
        return path

    # --- értesítések ---
    def add_notification(self, app, replaces, icon, summary, body, actions, urgency, timeout, local_action=None):
        now = time.strftime("%H:%M")
        if replaces:
            nid = replaces
            self._notes = [n for n in self._notes if n["id"] != nid]
            self._toasts = [t for t in self._toasts if t["id"] != nid]
        else:
            nid = self._next_id
            self._next_id += 1
        acts = [{"key": actions[i], "label": actions[i + 1]} for i in range(0, len(actions) - 1, 2)]
        tile = TILE_ALIAS.get(icon, icon)
        if not tile or "/" in tile or not os.path.exists(os.path.join(ui.ICON_DIR, f"app-{tile}.svg")):
            tile = "app"
        n = {"id": nid, "app": app or "", "icon": icon or "bell", "tile": tile, "summary": summary or "", "body": body or "",
             "actions": [a for a in acts if a["key"] != "default"], "hasDefault": any(a["key"] == "default" for a in acts),
             "urgency": urgency, "time": now, "read": self._popup == "center", "local": local_action or ""}
        self._notes = ([n] + self._notes)[:50]
        self.notificationsChanged.emit()
        # buborék: kritikus marad, amíg be nem zárják; egyébként a kért ideig (alapból 6 mp)
        self._toasts = ([n] + self._toasts)[:3]
        self.toastsChanged.emit()
        ms = 6000 if timeout is None or timeout < 0 else timeout
        if urgency < 2 and ms > 0:
            QTimer.singleShot(ms, lambda: self._expire(nid))
        self._show_toast()
        self.write_state(last=n)
        return nid

    def _expire(self, nid):
        if any(t["id"] == nid for t in self._toasts):
            self._toasts = [t for t in self._toasts if t["id"] != nid]
            self.toastsChanged.emit()
            self.notify_obj_adaptor.NotificationClosed.emit(nid, 1)
            self._show_toast()
            self.write_state()

    def close_notification(self, nid, reason=2):
        before = len(self._toasts) + len(self._notes)
        self._toasts = [t for t in self._toasts if t["id"] != nid]
        self._notes = [n for n in self._notes if n["id"] != nid]
        if len(self._toasts) + len(self._notes) != before:
            self.toastsChanged.emit()
            self.notificationsChanged.emit()
            self.notify_obj_adaptor.NotificationClosed.emit(nid, reason)
            self._show_toast()
            self.write_state()

    @pyqtSlot(int)
    def dismissToast(self, nid):
        self._toasts = [t for t in self._toasts if t["id"] != nid]
        self.toastsChanged.emit()
        self._show_toast()
        self.write_state()

    @pyqtSlot(int)
    def dismiss(self, nid):
        self.close_notification(nid, 2)

    @pyqtSlot()
    def clearAll(self):
        for n in list(self._notes):
            self.notify_obj_adaptor.NotificationClosed.emit(n["id"], 2)
        self._notes = []
        self._toasts = []
        self.notificationsChanged.emit()
        self.toastsChanged.emit()
        self._show_toast()
        self.write_state()

    @pyqtSlot(int, str)
    def invoke(self, nid, key):
        for n in self._notes:
            if n["id"] == nid:
                if n["local"]:
                    ui.spawn(n["local"])
                else:
                    self.notify_obj_adaptor.ActionInvoked.emit(nid, key or "default")
                break
        self._hide_popups()
        self.close_notification(nid, 2)

    def _show_toast(self):
        if self._toasts:
            self._place_toast()
            if not self.toast.isVisible():
                self.toast.show()
            self.toast.raise_()
        elif self.toast.isVisible():
            self.toast.hide()

    def _place_toast(self):
        h = max(10, int(self.toast.rootObject().property("implicitHeight") or 10))
        self.toast.setGeometry(self.sw - TOAST_W - 10, TOPBAR_HEIGHT + 8, TOAST_W, h)

    def local_note(self, icon, summary, body="", action=None, urgency=1):
        self.add_notification("Fúzió", 0, icon, summary, body, [], urgency, -1, local_action=action)

    # --- időzített lekérdezések ---
    def tick_clock(self):
        t = time.localtime()
        c = {"time": time.strftime("%H:%M", t),
             "date": f"{t.tm_year}. {HU_MONTHS[t.tm_mon - 1]} {t.tm_mday}.",
             "long": f"{t.tm_year}. {HU_MONTHS[t.tm_mon - 1]} {t.tm_mday}., {HU_DAYS[t.tm_wday]}",
             "year": t.tm_year, "month": t.tm_mon, "day": t.tm_mday}
        if c != self._clock:
            self._clock = c
            self.clockChanged.emit()

    def tick_wifi(self):
        """tartalék (0.0.95): csak ha a Fusion Core Network modulja nem érhető el — 5 mp-enként az iwd-t kérdezi"""
        if self._core_net:
            return
        st = fusion_net.state()
        w = {"ok": st.get("ok", False), "state": st.get("state", ""), "ssid": st.get("ssid", ""),
             "device": st.get("device", ""), "ip": st.get("ip", ""), "level": 0}
        if w["state"] == "connected":
            for n in fusion_net.networks(st):
                if n["connected"]:
                    w["level"] = n["level"]
                    break
        self.apply_wifi(w)

    # --- Fusion Core, Network modul (0.0.95): a Wi-Fi állapota jelzésből, lekérdezés nélkül ---
    CORE_NET_STATE = {"off": "kikapcsolva", "none": "nincs eszköz", "unavailable": "nincs"}

    def start_core_net(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusServiceWatcher
        self._core_net = False
        self._core_props = {}
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return
        bus.connect("org.fusionos.Core", "/org/fusionos/Core/Network", "org.freedesktop.DBus.Properties",
                    "PropertiesChanged", self._core_net_changed)
        self._core_watch = QDBusServiceWatcher("org.fusionos.Core", bus,
                                               QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)
        self._core_watch.serviceOwnerChanged.connect(lambda name, old, new: self._core_net_load() if new
                                                     else self._core_net_lost())
        self._core_net_load()

    def _core_net_load(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
        m = QDBusMessage.createMethodCall("org.fusionos.Core", "/org/fusionos/Core/Network",
                                          "org.freedesktop.DBus.Properties", "GetAll")
        m.setArguments(["org.fusionos.Core.Network"])
        self._core_pending = QDBusPendingCallWatcher(QDBusConnection.sessionBus().asyncCall(m, 10000), self)

        def done(w):
            from PyQt6.QtDBus import QDBusPendingReply
            r = QDBusPendingReply(w)
            if r.isError() or not isinstance(r.value(), dict):
                self._core_net_lost()          # a Python-változatban nincs Network modul → marad a lekérdezés
                return
            self._core_props = dict(r.value())
            self._core_net = True
            print("fusion-shell: Wi-Fi: a Fusion Core jelzéseiből (nincs 5 mp-es lekérdezés)", flush=True)
            self._core_net_apply()
        self._core_pending.finished.connect(done)

    def _core_net_lost(self):
        if self._core_net:
            print("fusion-shell: Wi-Fi: a Fusion Core nem érhető el — 5 mp-es lekérdezés", flush=True)
        self._core_net = False

    @pyqtSlot("QDBusMessage")
    def _core_net_changed(self, msg):
        args = msg.arguments()
        if len(args) < 2 or args[0] != "org.fusionos.Core.Network" or not self._core_net:
            return
        self._core_props.update(dict(args[1]))
        self._core_net_apply()

    def _core_net_apply(self):
        p = self._core_props
        state = p.get("WifiState", "")
        w = {"ok": bool(p.get("Available")), "state": self.CORE_NET_STATE.get(state, state), "ssid": p.get("Ssid", ""),
             "device": p.get("WifiDevice", ""), "ip": p.get("WifiIp", ""),
             "level": max(0, int(p.get("SignalLevel", -1))) if state == "connected" else 0}
        self.apply_wifi(w)

    def apply_wifi(self, w):
        old = self._wifi
        now = time.monotonic()
        if w != old:
            self._wifi = w
            self.wifiChanged.emit()
            if not self._first and old.get("state") != w["state"]:
                if w["state"] == "connected":
                    lost = getattr(self, "_wifi_lost", None)
                    self._wifi_lost = None
                    # a csatorna a naplóba (a hibajelentés WI-FI része mutatja: vált-e a router csatornát)
                    rc, link = ui.run(["iw", "dev", w["device"] or "wlan0", "link"], timeout=3)
                    fq = next((l.split(":", 1)[1].strip() for l in link.splitlines() if l.strip().startswith("freq:")), "?")
                    print(f"fusion-shell: Wi-Fi: kapcsolódva — frekvencia: {fq} MHz", flush=True)
                    if lost and not lost.get("notified"):
                        # rövid kiesés (pl. a router csatornát vált): csak a naplóba — nincs értesítés (0.0.40)
                        print(f"fusion-shell: Wi-Fi: rövid megszakadás ({now - lost['t']:.0f} mp), visszakapcsolódott: {w['ssid']}",
                              flush=True)
                    else:
                        self.local_note("wifi", "Wi-Fi: kapcsolódva", w["ssid"] + (f"  ({w['ip']})" if w["ip"] else ""))
                elif w["state"] == "kikapcsolva":
                    # szándékos kikapcsolás (a gép Wi-Fi-gombja — 0.0.96 —, vagy a Beállítások): azonnal szól, és nem
                    # jön utána „a kapcsolat megszakadt”
                    self._wifi_lost = None
                    self.local_note("wifi", "Wi-Fi kikapcsolva", "Bekapcsolás: a gép Wi-Fi-gombja vagy Beállítások → Wi-Fi",
                                    "fusion-settings wifi")
                elif old.get("state") == "connected":
                    self._wifi_lost = {"t": now, "ssid": old.get("ssid", ""), "notified": False}
                    # jelzésből működve nincs 5 mp-es ütem: a türelmi idő végén magától újranéz (0.0.95)
                    QTimer.singleShot(int(WIFI_DROP_GRACE * 1000) + 200, lambda: self.apply_wifi(dict(self._wifi)))
        lost = getattr(self, "_wifi_lost", None)
        if lost and not lost["notified"] and w["state"] != "connected" and now - lost["t"] >= WIFI_DROP_GRACE:
            lost["notified"] = True
            self.local_note("wifi", "Wi-Fi: a kapcsolat megszakadt", lost["ssid"], "fusion-settings wifi")

    def tick_lid(self, devs):
        """fedél: ha lecsukták, de a gép ébren marad (lézer / nyomtató csatlakozik → fusion-keepawake),
        a kijelző kikapcsol; felnyitáskor visszakapcsol"""
        state = ""
        for f in glob.glob("/proc/acpi/button/lid/*/state"):
            try:
                state = open(f).read().split(":")[-1].strip()
            except OSError:
                pass
        if not state or state == self._lid:
            return
        prev, self._lid = self._lid, state
        if state == "closed" and prev == "open":
            # külső kijelzővel a munka a külső képernyőn folytatódik — ott nem kapcsolunk ki semmit
            if self._core_gfx:                    # 0.0.100: a Core Graphics moduljából, alfolyamat nélkül
                external = int(self._core_gfx_props.get("ConnectedOutputs", 1)) > 1
            else:
                rc, out = ui.run(["xrandr", "--query"], timeout=3)
                external = out.count(" connected") > 1
            if not external:
                ui.run(["xset", "+dpms"], timeout=3)
                ui.run(["xset", "dpms", "force", "off"], timeout=3)
            names = [d["name"] for d in devs if d["present"]]
            if names:
                self.local_note("laser" if any(d["role"] == "laser" and d["present"] for d in devs) else "printer",
                                "Fedél lecsukva — a gép ébren marad", ", ".join(names) + " csatlakoztatva; a kijelző kikapcsolt")
        elif prev == "closed":
            ui.run(["xset", "dpms", "force", "on"], timeout=3)
            self.tick_screen()      # a tétlenségi idő (Beállítások → Rendszer → Energia) újra érvényes

    def tick_devices(self):
        """2 mp-enként: a fedél állapota (ennek nincs jelzése felhasználói jogon); az eszközök és a meghajtók csak akkor,
        ha a Fusion Core Devices modulja nem érhető el (0.0.96 óta onnan jelzésből jönnek — start_core_dev)"""
        if self._core_dev:
            self.tick_lid(self._devices)
            return
        devs = fdev.present()      # Fúzió API: minden .role szerep (egy új szerep kódváltozás nélkül megjelenik)
        media = []
        try:
            with open("/proc/self/mounts") as f:
                for line in f:
                    parts = line.split()
                    mp = parts[1].replace("\\040", " ")
                    if mp.startswith(MEDIA_DIR + "/"):
                        media.append({"name": os.path.basename(mp), "path": mp})
        except OSError:
            pass
        self.tick_lid(devs)
        self.apply_devices(devs, media)

    # --- Fusion Core, Devices modul (0.0.96): szerepek és meghajtók jelzésből ---
    def start_core_dev(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusServiceWatcher
        self._core_dev = False
        self._core_dev_props = {}
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return
        bus.connect("org.fusionos.Core", "/org/fusionos/Core/Devices", "org.freedesktop.DBus.Properties",
                    "PropertiesChanged", self._core_dev_changed)
        self._core_dev_watch = QDBusServiceWatcher("org.fusionos.Core", bus,
                                                   QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)
        self._core_dev_watch.serviceOwnerChanged.connect(lambda name, old, new: self._core_dev_load() if new
                                                         else self._core_dev_lost())
        self._core_dev_load()

    def _core_dev_load(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
        m = QDBusMessage.createMethodCall("org.fusionos.Core", "/org/fusionos/Core/Devices",
                                          "org.freedesktop.DBus.Properties", "GetAll")
        m.setArguments(["org.fusionos.Core.Devices"])
        self._core_dev_pending = QDBusPendingCallWatcher(QDBusConnection.sessionBus().asyncCall(m, 10000), self)

        def done(w):
            from PyQt6.QtDBus import QDBusPendingReply
            r = QDBusPendingReply(w)
            v = r.value() if not r.isError() else None
            if not isinstance(v, dict) or "Roles" not in v:
                self._core_dev_lost()          # a Python-változatban nincs Devices modul → marad a lekérdezés
                return
            self._core_dev_props = dict(v)
            self._core_dev = True
            print("fusion-shell: eszközök: a Fusion Core jelzéseiből (nincs 2 mp-es lekérdezés)", flush=True)
            self._core_dev_apply()
        self._core_dev_pending.finished.connect(done)

    def _core_dev_lost(self):
        if self._core_dev:
            print("fusion-shell: eszközök: a Fusion Core nem érhető el — 2 mp-es lekérdezés", flush=True)
        self._core_dev = False

    @pyqtSlot("QDBusMessage")
    def _core_dev_changed(self, msg):
        args = msg.arguments()
        if len(args) < 2 or args[0] != "org.fusionos.Core.Devices" or not self._core_dev:
            return
        self._core_dev_props.update(dict(args[1]))
        self._core_dev_apply()

    @staticmethod
    def _dbus_rows(v):
        """az a(ssbs) / a(ss) a PyQt6-ban QDBusArgument-ként jön: soronként kibontjuk"""
        from PyQt6.QtDBus import QDBusArgument
        if not isinstance(v, QDBusArgument):
            return [list(x) for x in (v or [])]
        rows = []
        v.beginArray()
        while not v.atEnd():
            v.beginStructure()
            row = []
            while not v.atEnd():
                row.append(v.asVariant())
            v.endStructure()
            rows.append(row)
        v.endArray()
        return rows

    def _core_dev_apply(self):
        p = self._core_dev_props
        for k in ("Roles", "Media"):
            if not isinstance(p.get(k), list):
                p[k] = self._dbus_rows(p.get(k))
        devs = [{"role": r[0], "name": r[1], "present": bool(r[2]), "dev": r[3]} for r in p["Roles"] if len(r) == 4]
        media = [{"name": m[0], "path": m[1]} for m in p["Media"] if len(m) == 2]
        self.apply_devices(devs, media)

    # --- Fusion Core, Process modul (0.0.101): az irányítópult processzor- és memória-köre ---
    def start_core_proc(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusServiceWatcher
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return
        bus.connect("org.fusionos.Core", "/org/fusionos/Core/Process", "org.freedesktop.DBus.Properties",
                    "PropertiesChanged", self._core_proc_changed)
        self._core_proc_watch = QDBusServiceWatcher("org.fusionos.Core", bus,
                                                    QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)

        def owner(name, old, new):
            self._core_proc_sub = False            # a Core újraindult (vagy leállt): a feliratkozás vele együtt elveszett
            if not new:
                self.dash.set_core_process({})
            self._core_proc_want(self._dash_visible())
        self._core_proc_watch.serviceOwnerChanged.connect(owner)
        self._core_proc_want(self._dash_visible())

    def _dash_visible(self):
        """látszik-e az irányítópult: be van kapcsolva, és az aktuális asztalon nincs (majdnem) teljes képernyős
        ablak — ha nem látszik, a Core nem mér (a processzor-kör úgysem látható)"""
        if not self.dash.enabled:
            return False
        try:
            sw, sh = self.x.screen_size()
            cur = self._desk[0] if self._desk else 0
            for w in self._windows:
                if w.get("hidden") or w.get("desktop") not in (cur, -1):
                    continue
                (fx, fy, fw, fh), _e = self.x.frame(w["id"])
                if fw >= 0.9 * sw and fh >= 0.8 * sh:
                    return False
        except Exception:
            pass
        return True

    def _core_proc_want(self, on):
        """feliratkozás, amíg az irányítópult látszik — a Core csak addig mér (nincs fölösleges ébredés)"""
        if bool(on) == self._core_proc_sub:
            return
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
        bus = QDBusConnection.sessionBus()
        m = QDBusMessage.createMethodCall("org.fusionos.Core", "/org/fusionos/Core/Process", "org.fusionos.Core.Process",
                                          "Subscribe" if on else "Unsubscribe")
        self._core_proc_sub = bool(on)
        w = QDBusPendingCallWatcher(bus.asyncCall(m, 10000), self)

        def done(w):
            from PyQt6.QtDBus import QDBusPendingReply
            if QDBusPendingReply(w).isError():        # nincs Process modul (Python-változat): a Python-mérés marad
                self._core_proc_sub = False
                self.dash.set_core_process({})
                return
            if on:
                self._core_proc_load()
            else:
                self.dash.set_core_process({})
        w.finished.connect(done)
        self._core_proc_pending = w

    def _core_proc_load(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
        m = QDBusMessage.createMethodCall("org.fusionos.Core", "/org/fusionos/Core/Process",
                                          "org.freedesktop.DBus.Properties", "GetAll")
        m.setArguments(["org.fusionos.Core.Process"])
        w = QDBusPendingCallWatcher(QDBusConnection.sessionBus().asyncCall(m, 10000), self)

        def done(w):
            from PyQt6.QtDBus import QDBusPendingReply
            r = QDBusPendingReply(w)
            v = r.value() if not r.isError() else None
            if isinstance(v, dict) and "CpuPercent" in v and self._core_proc_sub:
                self._core_proc_props = dict(v)
                self.dash.set_core_process(self._core_proc_props)
        w.finished.connect(done)
        self._core_proc_load_w = w

    @pyqtSlot("QDBusMessage")
    def _core_proc_changed(self, msg):
        args = msg.arguments()
        if len(args) < 2 or args[0] != "org.fusionos.Core.Process" or not self._core_proc_sub:
            return
        self._core_proc_props.update(dict(args[1]))
        self.dash.set_core_process(self._core_proc_props)

    # --- Fusion Core, Graphics modul (0.0.100): külső kijelző be / ki értesítés, a fedélnél a kijelzők száma ---
    def start_core_gfx(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusServiceWatcher
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return
        bus.connect("org.fusionos.Core", "/org/fusionos/Core/Graphics", "org.freedesktop.DBus.Properties",
                    "PropertiesChanged", self._core_gfx_changed)
        self._core_gfx_watch = QDBusServiceWatcher("org.fusionos.Core", bus,
                                                   QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)
        self._core_gfx_watch.serviceOwnerChanged.connect(lambda name, old, new: self._core_gfx_load() if new
                                                         else setattr(self, "_core_gfx", False))
        self._core_gfx_load()

    def _core_gfx_load(self):
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
        m = QDBusMessage.createMethodCall("org.fusionos.Core", "/org/fusionos/Core/Graphics",
                                          "org.freedesktop.DBus.Properties", "GetAll")
        m.setArguments(["org.fusionos.Core.Graphics"])
        self._core_gfx_pending = QDBusPendingCallWatcher(QDBusConnection.sessionBus().asyncCall(m, 10000), self)

        def done(w):
            from PyQt6.QtDBus import QDBusPendingReply
            r = QDBusPendingReply(w)
            v = r.value() if not r.isError() else None
            if not isinstance(v, dict) or "Outputs" not in v:
                self._core_gfx = False             # nincs Graphics modul (Python-változat): a fedélnél xrandr
                return
            self._core_gfx_props = dict(v)
            self._core_gfx_props["Outputs"] = self._dbus_rows(v.get("Outputs"))
            self._core_gfx = True
        self._core_gfx_pending.finished.connect(done)

    @pyqtSlot("QDBusMessage")
    def _core_gfx_changed(self, msg):
        args = msg.arguments()
        if len(args) < 2 or args[0] != "org.fusionos.Core.Graphics" or not self._core_gfx:
            return
        new = dict(args[1])
        if "Outputs" in new:
            new["Outputs"] = self._dbus_rows(new["Outputs"])
            old = {o[0]: o for o in self._core_gfx_props.get("Outputs", []) if len(o) == 5}
            for o in new["Outputs"]:
                if len(o) != 5 or o[0] not in old or bool(old[o[0]][2]) == bool(o[2]) or o[0].startswith(("eDP", "LVDS", "DSI")):
                    continue
                if o[2]:
                    self.local_note("display", f"Külső kijelző csatlakoztatva: {o[0]}",
                                    (o[4] + " — " if o[4] else "") + "beállítás: Beállítások → Kijelző", "fusion-settings display")
                else:
                    self.local_note("display", f"Külső kijelző leválasztva: {o[0]}", "", "fusion-settings display")
        self._core_gfx_props.update(new)

    def apply_devices(self, devs, media):
        if devs != self._devices or media != self._media:
            if not self._first:
                old = {d["role"]: d for d in self._devices}
                for d in devs:
                    o = old.get(d["role"])
                    if o and o["present"] != d["present"]:
                        if d["present"]:
                            self.local_note(d["role"], f"{d['name']}: csatlakoztatva", f"{d['dev']} — /dev/fusion/{d['role']}")
                        else:
                            self.local_note(d["role"], f"{d['name']}: leválasztva", "", "fusion-settings devices")
                oldm = {m["path"] for m in self._media}
                for m in media:
                    if m["path"] not in oldm:
                        self.local_note("drive-usb", f"Meghajtó csatlakoztatva: {m['name']}",
                                        "Kattintson a megnyitáshoz", f"fusion-files {m['path']}")
                newm = {m["path"] for m in media}
                for m in self._media:
                    if m["path"] not in newm:
                        self.local_note("drive-usb", f"Meghajtó leválasztva: {m['name']}")
            self._devices, self._media = devs, media
            self.devicesChanged.emit()

    def tick_dash(self):
        self.dash.tick_slow()
        self._core_proc_want(self._dash_visible())
        if not self.desk.isVisible():
            self.desk.show()

    def startup_notes(self):
        if os.path.exists("/run/fusion/image-changed"):
            self.local_note("download", "Fúzió frissült", ui.fusion_version())
        self._first = False

    def write_state(self, last=None):
        st = {"pid": os.getpid(), "ready": getattr(self, "_ready", False), "menu": self._menu_open,
              "overlay": self._overlay, "dock": [d["key"] + ("*" if d["windows"] else "") for d in self._dock],
              "popup": self._popup, "windows": len(self._windows), "notifications": len(self._notes),
              "desktop": self._desk[0], "desktops": self._desk[1], "clips": len(self._clips),
              "windesk": {w["title"][:40]: w.get("desktop", -1) for w in self._windows},
              "taskicons": sorted({("file" if w.get("iconFile") else w.get("icon", "app")) for w in self._windows}),
              "dashboard": bool(getattr(self, "desk", None) and self.desk.isVisible()), "printer": self.dash.printer.get("state", ""),
              "unread": self.unread, "toasts": len(self._toasts),
              "wifi": self._wifi.get("state", ""), "devices": [d["role"] for d in self._devices if d["present"]],
              "media": [m["path"] for m in self._media],
              "sound": {"ok": self._sound.get("ok", False), "volume": self._sound.get("volume", 0), "mute": self._sound.get("mute", False),
                        "sinks": len(self._sound.get("sinks", [])), "server": self._sound.get("server", "")}}
        if getattr(self, "screen", None) is not None:
            st["screen"] = self.screen.state()
        if last is not None:
            st["last"] = {"app": last["app"], "summary": last["summary"], "body": last["body"]}
        else:
            old = ui.load_json(STATE_FILE, {})
            if "last" in old:
                st["last"] = old["last"]
        ui.save_json(STATE_FILE, st)


def main():
    app, _engine = ui.create_app("fusion-shell", "Fúzió Shell", "app")
    app.setQuitOnLastWindowClosed(False)
    shell = Shell(app)

    # értesítés-szolgáltatás a munkamenet-buszon
    bus = QDBusConnection.sessionBus()
    nobj = NotifyObject()
    shell.notify_obj_adaptor = NotifyAdaptor(nobj, shell)
    if not bus.isConnected():
        print("fusion-shell: nincs munkamenet-busz (D-Bus) — értesítések csak belsőleg", file=sys.stderr)
    elif not bus.registerObject("/org/freedesktop/Notifications", nobj):
        print("fusion-shell: az értesítés-objektum nem regisztrálható", file=sys.stderr)
    elif not bus.registerService("org.freedesktop.Notifications"):
        print("fusion-shell: az org.freedesktop.Notifications már foglalt", file=sys.stderr)
    shell.screen = ScreenGuard(app, bus)      # kijelző: tétlenség után ki, videó alatt nem (0.0.75)
    err = shell.screen.register()
    if err:
        print("fusion-shell: kijelző-ébren tartás: " + err, file=sys.stderr)

    shell.build_windows()
    shell.snapper = Snapper(QML, app)       # ablakok igazítása a képernyő széléhez (0.0.55)
    ui.on_signal(app, signal.SIGUSR1, shell.toggleMenu)
    ui.on_signal(app, signal.SIGUSR2, shell.toggleClips)
    ui.on_signal(app, signal.SIGRTMIN + 1, shell.toggleLibrary)      # fusion-shell library (Super+A)
    ui.on_signal(app, signal.SIGRTMIN + 2, shell.toggleOverview)     # fusion-shell overview (Super+W)
    shell.watch_clipboard()
    QTimer.singleShot(15000, shell.refresh_file_index)   # a fájlkereső indexe az indulás után kicsivel
    try:
        with open(os.path.join(ui.RUNTIME, "fusion-shell.pid"), "w") as f:
            f.write(f"{os.getpid()}\n")
    except OSError:
        pass

    shell.tick_clock(); shell.poll_windows(); shell.tick_devices(); shell.tick_screen(); shell.tick_wifi(); shell.start_sound()
    shell.start_core_net()
    shell.start_core_dev()
    shell.start_core_gfx()
    shell.start_core_proc()
    shell.startup_notes()
    shell.write_state()
    timers = []
    for ms, fn in ((1000, shell.tick_clock), (500, shell.poll_windows), (200, shell.tick_dock), (2000, shell.tick_devices), (5000, shell.tick_wifi),
                   (2000, shell.dash.tick_fast), (5000, shell.tick_dash), (3000, shell.tick_programs), (5000, shell.tick_screen),
                   (15000, shell.tick_thumbs)):
        t = QTimer(app)
        t.timeout.connect(fn)
        t.start(ms)
        timers.append(t)
    app._timers = timers

    # Lomtár: automatikus ürítés a beállítás szerint (Beállítások → Rendszer) — 1 perc után, majd 6 óránként, háttérszálon
    def trash_auto():
        def work():
            try:
                import fusion_trash
                n = fusion_trash.auto_purge()
                if n:
                    print(f"fusion-shell: Lomtár — {n} régi elem automatikusan törölve", flush=True)
            except Exception as e:      # a Lomtár hibája nem állíthatja meg a Shellt
                print(f"fusion-shell: Lomtár automatikus ürítése: {e}", flush=True)
        threading.Thread(target=work, daemon=True).start()
    QTimer.singleShot(60000, trash_auto)
    tt = QTimer(app)
    tt.timeout.connect(trash_auto)
    tt.start(6 * 3600 * 1000)
    timers.append(tt)

    def teardown():
        """leállításkor (pl. újraindítás a rajzolási mód váltása után) előbb a QML-felületek ürülnek ki, amíg a
        Shell-objektum még él — különben a kötések „Cannot read property … of null” sorokkal töltik a naplót"""
        for t in timers:
            t.stop()
        for name in ("toast", "snd", "cal", "center", "powerv", "dockmenu", "clipv", "overview", "library", "menu", "dockv", "panel", "desk"):
            v = getattr(shell, name, None)
            if v is not None:
                v.hide()
                v.setSource(QUrl())
    app.aboutToQuit.connect(teardown)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
