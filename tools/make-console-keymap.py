#!/usr/bin/env python3
"""magyar konzol-billentyűtérkép az initramfs mentőhéjához (0.0.93; István: „A spec karaktereket nem tudom beírni,
AltGr+W pl.”) — a busybox `loadkmap` bináris formátuma („bkeymap” + 256 jelző bájt + térképenként 128 × uint16).

Az alap a kernel saját (amerikai) térképe (tools/data/kernel-defkeymap.bmap: a 7.0-s kernel `dumpkmap`-je, QEMU-ban
kimentve); erre kerül rá a magyar QWERTZ (az X `hu` kiosztásának betűi: /usr/share/X11/xkb/symbols/hu, def_102,
def_qwertz, def_dead, def_common). A holt billentyűk itt egyszerű jelet adnak (~ ˇ ^ ˘ ° ˛ ` ˙ ´ ˝ ¨ ¸).

    python3 tools/make-console-keymap.py   →   initramfs/fusion/hu.bmap
"""
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "tools", "data", "kernel-defkeymap.bmap")
OUT = os.path.join(ROOT, "initramfs", "fusion", "hu.bmap")

# billentyűkód: (alap, Shift, AltGr, Shift+AltGr) — None: marad az alaptérképé
HU = {
    41: ("0", "§", "¬", None),
    2: ("1", "'", "~", "~"), 3: ("2", '"', "ˇ", "ˇ"), 4: ("3", "+", "^", "^"), 5: ("4", "!", "˘", "˘"),
    6: ("5", "%", "°", "°"), 7: ("6", "/", "˛", "˛"), 8: ("7", "=", "`", "`"), 9: ("8", "(", "˙", "˙"),
    10: ("9", ")", "´", "´"), 11: ("ö", "Ö", "˝", "˝"), 12: ("ü", "Ü", "¨", "¨"), 13: ("ó", "Ó", "¸", "¸"),
    16: ("q", "Q", "\\", None), 17: ("w", "W", "|", None), 18: ("e", "E", "Ä", None), 21: ("z", "Z", "–", None),
    22: ("u", "U", "€", None), 23: ("i", "I", "Í", "í"), 24: ("o", "O", "„", None), 25: ("p", "P", "”", None),
    26: ("ő", "Ő", "÷", None), 27: ("ú", "Ú", "×", None),
    30: ("a", "A", "ä", "Ä"), 31: ("s", "S", "đ", None), 32: ("d", "D", "Đ", None), 33: ("f", "F", "[", None),
    34: ("g", "G", "]", None), 36: ("j", "J", "í", "Í"), 37: ("k", "K", "ł", None), 38: ("l", "L", "Ł", None),
    39: ("é", "É", "$", "¢"), 40: ("á", "Á", "ß", "ẞ"), 43: ("ű", "Ű", "¤", None),
    86: ("í", "Í", "<", ">"), 44: ("y", "Y", ">", None), 45: ("x", "X", "#", None), 46: ("c", "C", "&", None),
    47: ("v", "V", "@", None), 48: ("b", "B", "{", None), 49: ("n", "N", "}", None), 50: ("m", "M", "<", None),
    51: (",", "?", ";", None), 52: (".", ":", ">", None), 53: ("-", "_", "*", None),
}


def sym(ch):
    """a kernel billentyűjele: angol betű → KT_LETTER (a Caps Lock is hat rá), más ASCII → KT_LATIN, minden egyéb
    Unicode (érték ^ 0xf000 — a kernel ebből tudja, hogy közvetlenül kiírandó UTF-8 jel)"""
    c = ord(ch)
    if ch.isascii() and ch.isalpha():
        return 0x0B00 | c
    if c < 0x80:
        return c
    return c ^ 0xF000


def main():
    d = open(BASE, "rb").read()
    assert d[:7] == b"bkeymap", "nem bkeymap"
    flags = list(d[7:263])
    maps, off = {}, 263
    for i in range(256):
        if flags[i]:
            maps[i] = list(struct.unpack("<128H", d[off:off + 256]))
            off += 256
    # Shift+AltGr (3): a Shift-térkép másolata, erre jönnek a negyedik oszlop jelei
    if 3 not in maps:
        maps[3] = list(maps[1])
        flags[3] = 1
    for key, cols in HU.items():
        for m, ch in zip((0, 1, 2, 3), cols):
            if ch is not None:
                maps[m][key] = sym(ch)
    # QWERTZ: a Ctrl / Alt térképeken is felcserélődik az y és a z (Ctrl+Z = 21-es billentyű)
    for m in maps:
        if m not in (0, 1, 2, 3):
            maps[m][21], maps[m][44] = maps[m][44], maps[m][21]
    out = b"bkeymap" + bytes(flags)
    for i in range(256):
        if flags[i]:
            out += struct.pack("<128H", *maps[i])
    with open(OUT, "wb") as f:
        f.write(out)
    print(f"{OUT}: {len(out)} bájt, térképek: {[i for i in range(256) if flags[i]]}")


if __name__ == "__main__":
    main()
