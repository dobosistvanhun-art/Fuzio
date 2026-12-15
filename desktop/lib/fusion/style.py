"""style — a Fúzió Desktop megjelenése (0.0.87, COSMIC-szerű): kiemelőszín, lekerekítés, kompozitor

    load() / save(**kw)     a felhasználó választása: ~/.config/fusion/style.json
                            {"accent": "#2f81f7", "corners": "round|slight|square", "compositor": true}
    qml(s=None)             a QML-nek (Theme.qml a `fusionStyle` környezeti tulajdonságból): accent, accentDim, radius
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
DEFAULTS = {"accent": "#2f81f7", "corners": "round", "compositor": True}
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
        elif k == "compositor":
            s[k] = bool(v)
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


def qml(s=None):
    s = s or load()
    return {"accent": s["accent"], "accentDim": _dim(s["accent"]), "radius": _corner(s)[2], "corners": s["corners"]}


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
    plain = ['"window_type = \'desktop\'"', '"name = \'Fusion Panel\'"',
             '"_NET_WM_STATE@[*]:32a = \'_NET_WM_STATE_FULLSCREEN\'"']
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
