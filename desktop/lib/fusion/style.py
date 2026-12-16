"""style — a Fúzió Desktop megjelenése (0.0.87 COSMIC-szerű, 0.0.88 István látványterve): kiemelőszín, lekerekítés,
kompozitor, háttérkép, áttetsző (üveg) panelek elmosással

    load() / save(**kw)     a felhasználó választása: ~/.config/fusion/style.json
                            {"accent": "#8b7cf6", "corners": "round|slight|square", "compositor": true,
                             "wallpaper": "ibolya|ocean|ej|sima", "blur": true}
    qml(s=None)             a QML-nek (Theme.qml a `fusionStyle` környezeti tulajdonságból): accent, accentDim, radius,
                            glass (áttetsző panelek: csak futó kompozitorral), wallpaper (fájl-URL vagy "")
    compositor_backend()    a kijelzőprofil kulcsa (session.compositor: glx | xrender | off) — a Hardware Layer írja
    picom_conf(s=None)      a picom beállítófájl szövege (lekerekített sarkok, árnyék, áttűnés)
    jwm_style(s=None)       a JWM ablakkeret-stílusa (a kiemelőszín az aktív ablak keretén); a system.jwmrc
                            <Include>-olja: ~/.cache/fusion/style/jwm-style.xml
    write_session()         a két fájl a ~/.cache/fusion/style/ alá → (picom, jwm) útvonal

A COSMIC-ból csak az ötlet: kód, ikon, kép nem. Általános: a kompozitor módját a kijelzőprofil adja, nincs
gépre szabott feltétel.
"""
import json
import os
import re
import shlex

CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "fusion", "style.json")
DISPLAY_ENV = "/run/fusion/hardware/display.env"

# kiemelőszínek: (azonosító, név, szín)
ACCENTS = [
    ("ibolya", "Ibolya", "#8b7cf6"),
    ("kek", "Kék", "#2f81f7"),
    ("turkiz", "Türkiz", "#2bb5a8"),
    ("zold", "Zöld", "#3fb950"),
    ("sarga", "Sárga", "#d4a72c"),
    ("narancs", "Narancs", "#f0883e"),
    ("piros", "Piros", "#f85149"),
    ("lila", "Lila", "#a371f7"),
    ("rozsaszin", "Rózsaszín", "#db61a2"),
]
# lekerekítés: (azonosító, név, a programok elemei px, az ablakok sarka px)
CORNERS = [
    ("round", "Kerek", 8, 12),
    ("slight", "Kicsit kerek", 5, 8),
    ("square", "Szögletes", 2, 0),
]
# háttérképek (desktop/wallpapers, tools/make-wallpapers.py rajzolja): (azonosító, név); "sima" = egyszínű háttér
WALLPAPERS = [
    ("ibolya", "Ibolya hullám"),
    ("ocean", "Óceán"),
    ("ej", "Éjszaka"),
    ("sima", "Egyszínű"),
]
WALLPAPER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))), "wallpapers")
# a dokk (0.0.89): "auto" = nem foglal helyet, elbújik, ha egy ablak rálóg (a képernyő aljára húzott egérrel előjön);
# "fixed" = mindig látszik, a nagyított ablakok fölötte érnek véget (0.0.87–0.0.88)
DOCK_MODES = [("auto", "Automatikusan elbújik"), ("fixed", "Mindig látszik")]
DEFAULTS = {"accent": "#8b7cf6", "corners": "round", "compositor": True, "wallpaper": "ibolya", "blur": True,
            "dock": "auto"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def load():
    s = dict(DEFAULTS)
    try:
        with open(CONFIG, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            if isinstance(d.get("accent"), str) and _HEX.match(d["accent"]):
                s["accent"] = d["accent"].lower()
            if d.get("corners") in {c[0] for c in CORNERS}:
                s["corners"] = d["corners"]
            if isinstance(d.get("compositor"), bool):
                s["compositor"] = d["compositor"]
            if d.get("wallpaper") in {w[0] for w in WALLPAPERS}:
                s["wallpaper"] = d["wallpaper"]
            if isinstance(d.get("blur"), bool):
                s["blur"] = d["blur"]
            if d.get("dock") in {m[0] for m in DOCK_MODES}:
                s["dock"] = d["dock"]
    except (OSError, ValueError):
        pass
    return s


def save(**kw):
    s = load()
    for k, v in kw.items():
        if k == "accent":
            if not (isinstance(v, str) and _HEX.match(v)):
                raise ValueError(f"érvénytelen szín: {v}")
            s[k] = v.lower()
        elif k == "corners":
            if v not in {c[0] for c in CORNERS}:
                raise ValueError(f"ismeretlen lekerekítés: {v}")
            s[k] = v
        elif k in ("compositor", "blur"):
            s[k] = bool(v)
        elif k == "wallpaper":
            if v not in {w[0] for w in WALLPAPERS}:
                raise ValueError(f"ismeretlen háttérkép: {v}")
            s[k] = v
        elif k == "dock":
            if v not in {m[0] for m in DOCK_MODES}:
                raise ValueError(f"ismeretlen dokk-mód: {v} (auto vagy fixed)")
            s[k] = v
        else:
            raise ValueError(f"ismeretlen kulcs: {k}")
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG + ".tmp", "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    os.replace(CONFIG + ".tmp", CONFIG)
    return s


def _corner(s):
    return next(c for c in CORNERS if c[0] == s["corners"])


def _dim(hexcol, f=0.62):
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def wallpaper_path(s=None):
    s = s or load()
    p = os.path.join(WALLPAPER_DIR, s["wallpaper"] + ".jpg")
    return p if s["wallpaper"] != "sima" and os.path.isfile(p) else ""


def glass_active(s=None):
    """áttetsző panelek: csak ha a kompozitor be van kapcsolva, a profil engedi ÉS fut a picom (nélküle fekete lenne)"""
    s = s or load()
    if not s["compositor"] or compositor_backend() == "off":
        return False
    try:
        import subprocess
        return subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "picom"], capture_output=True).returncode == 0
    except OSError:
        return False


def qml(s=None):
    s = s or load()
    wp = wallpaper_path(s)
    return {"accent": s["accent"], "accentDim": _dim(s["accent"]), "radius": _corner(s)[2], "corners": s["corners"],
            "glass": (g := glass_active(s)), "blur": g and s["blur"] and compositor_backend() == "glx", "wallpaper": ("file://" + wp) if wp else "", "wallpaperId": s["wallpaper"], "dock": s["dock"]}


def compositor_backend(env_path=DISPLAY_ENV):
    """glx | xrender | off — a kijelzőprofil szerint (alapból xrender: mindenhol működik, GPU nélkül is)"""
    v = ""
    try:
        for line in open(env_path, encoding="utf-8"):
            if line.startswith("FUSION_PROFILE_SESSION_COMPOSITOR="):
                v = (shlex.split(line.split("=", 1)[1]) or [""])[0]
    except (OSError, ValueError):
        pass
    return v if v in ("glx", "xrender", "off") else "xrender"


def picom_conf(s=None, backend=None):
    s = s or load()
    r = _corner(s)[3]
    backend = backend or compositor_backend()
    # a felső sáv, az asztal (irányítópult) és a teljes képernyős ablakok: se sarok, se árnyék
    plain = ['"window_type = \'desktop\'"', '"name = \'Fusion Panel\'"', '"name = \'Fúzió Asztalok\'"',
             '"_NET_WM_STATE@[*]:32a = \'_NET_WM_STATE_FULLSCREEN\'"']
    # elmosás (0.0.88): csak OpenGL-módban (az XRender-es elmosás túl lassú), és csak a Fúzió Shell áttetsző ablakai
    # mögött — más programok ablakai mögött soha (a böngésző, a LightBurn nem lassul tőle)
    blur = ""
    if s.get("blur") and backend == "glx":
        blur = """
blur-method = "dual_kawase";
blur-strength = 6;
blur-background-exclude = [ "window_type = 'desktop'", "!name ~= '^(Fusion|Fúzió)'", "_GTK_FRAME_EXTENTS@:c" ];
"""
    return f"""# Fúzió — picom (a fusion-style generálja; ne szerkeszd — Beállítások → Asztal → Megjelenés)
backend = "{"glx" if backend == "glx" else "xrender"}";
vsync = true;
use-damage = true;
mark-wmwin-focused = true;
mark-ovredir-focused = true;
detect-client-opacity = true;
detect-transient = true;
unredir-if-possible = false;

corner-radius = {r};
rounded-corners-exclude = [ {", ".join(plain)} ];

shadow = true;
shadow-radius = 16;
shadow-opacity = 0.45;
shadow-offset-x = -14;
shadow-offset-y = -10;
shadow-exclude = [ {", ".join(plain + ['"_GTK_FRAME_EXTENTS@:c"', '"class_g = \'slop\'"'])} ];

fading = true;
fade-in-step = 0.09;
fade-out-step = 0.09;
fade-delta = 8;
fade-exclude = [ "window_type = 'desktop'" ];
{blur}
wintypes:
{{
  tooltip = {{ fade = true; shadow = false; }};
  dnd = {{ shadow = false; }};
  popup_menu = {{ shadow = true; }};
  dropdown_menu = {{ shadow = true; }};
}};
"""


def jwm_style(s=None):
    """a JWM ablakkerete: lapos, a címsor középre igazított címmel; az aktív ablak keretén a kiemelőszín"""
    s = s or load()
    acc = s["accent"]
    return f"""<?xml version="1.0"?>
<!-- Fúzió — ablakkeret (a fusion-style generálja a munkamenet indulásakor; Beállítások → Asztal → Megjelenés) -->
<JWM>
    <WindowStyle decorations="flat">
        <Font align="center">DejaVu Sans-10:bold</Font>
        <Width>1</Width>
        <Height>32</Height>
        <Corner>0</Corner>
        <Foreground>#8b949e</Foreground>
        <Background>#161b22</Background>
        <Outline>#2a3441</Outline>
        <Opacity>1.0</Opacity>
        <Active>
            <Foreground>#e6edf3</Foreground>
            <Background>#1c2430</Background>
            <Outline>{acc}</Outline>
            <Opacity>1.0</Opacity>
        </Active>
    </WindowStyle>
    <MenuStyle decorations="flat">
        <Font>DejaVu Sans-10</Font>
        <Foreground>#e6edf3</Foreground>
        <Background>#161b22</Background>
        <Outline>#2a3441</Outline>
        <Active>
            <Foreground>#ffffff</Foreground>
            <Background>{acc}</Background>
        </Active>
        <Opacity>1.0</Opacity>
    </MenuStyle>
</JWM>
"""


def session_dir(base=None):
    """~/.cache/fusion/style — a JWM <Include> a $HOME-ot kibontja (a ~ jelet a 2.4-es JWM nem; kipróbálva)"""
    return os.path.join(base or os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "fusion"), "style")


def write_session(base=None):
    d = session_dir(base)
    os.makedirs(d, exist_ok=True)
    s = load()
    out = []
    for name, text in (("picom.conf", picom_conf(s)), ("jwm-style.xml", jwm_style(s))):
        p = os.path.join(d, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(p + ".tmp", p)
        out.append(p)
    return tuple(out)
