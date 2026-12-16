# shellcheck shell=bash
# rootfs — a Fúzió rendszerkép (Ubuntu 24.04 minbase + Fusion) építése,
# tömörített, csak olvasható EROFS-képfájlba. Root kell hozzá (mmdebstrap, chroot).

ROOTFS_IMG_NAME="rootfs.erofs"
ROOTFS_MIRROR="${FUSION_MIRROR:-http://archive.ubuntu.com/ubuntu}"
# 0.0.97: a biztonsági frissítések is a fő tükörről (az archive.ubuntu.com is hordozza a noble-security-t, ugyanabból
# a poolból). A security.ubuntu.com egyes szerverei 2026-12-16-án órákig 404-et adtak a python3.12 …0.19 csomagjaira,
# miközben az index már felsorolta őket — a build (rendszerkép, Core, Wine …) emiatt elakadt. Felülírható.
ROOTFS_SECURITY="${FUSION_SECURITY_MIRROR:-$ROOTFS_MIRROR}"

rootfs_img() { printf '%s/%s' "$OUT_DIR" "$ROOTFS_IMG_NAME"; }

# igaz, ha a rendszerképet újra kell építeni (hiányzik, vagy frissebb a forrása)
# a rendszerkép bemeneteinek ujjlenyomata. 0.0.51: a forrásfájlok TARTALMA számít, nem a módosítási idejük —
# a kiadási tarball (git archive) a commit idejét adja a fájloknak, ezért egy korábbi buildnél „régebbinek”
# látszhattak, és a régi rendszerkép maradt (a ZBookon a 0.0.50 a 0.0.49 tartalmával készült).
# A nagy, előre fordított kimeneteknél (NVIDIA, Wine, nyomtató) elég a név + méret + idő.
rootfs_inputs_hash() {
    {
        (cd "$FUSION_ROOT" && find rootfs hardware devices fwr printer desktop programs tools VERSION -type f \
            -not -path '*/__pycache__/*' -not -name '*.pyc' -print0 2>/dev/null | sort -z | xargs -0 sha256sum)
        (cd "$BUILD_DIR" && find config -type f -print0 2>/dev/null | sort -z | xargs -0 sha256sum)
        nvidia_disabled || [ ! -d "$(nvidia_ko_dir)" ] || (cd "$(nvidia_ko_dir)" && find . -type f -printf '%P %s %T@\n' | sort)
        for d in "$(wine_out_dir)" "$(icu_out_dir)" "$(printer_out_dir)" "$(core_out_dir)"; do
            [ -d "$d" ] && (cd "$d" && find . -type f -printf '%P %s %T@\n' | sort)
        done
    } | sha256sum | cut -c1-64
}

rootfs_stale() {
    local img; img=$(rootfs_img)
    [ -r "$img" ] || return 0
    nvidia_ko_ready || return 0
    wine_ready || return 0
    icu_ready || return 0
    printer_ready || return 0
    [ "$(cat "$img.inputs" 2>/dev/null)" != "$(rootfs_inputs_hash)" ]
}

# a nem-root build lépésekből hívva: sudo-val újraindítja magát a rootfs lépésre
ensure_rootfs() {
    if [ "${1:-}" != "--force" ] && ! rootfs_stale; then
        info "rendszerkép naprakész: $(rootfs_img)"
        return 0
    fi
    if [ "$(id -u)" -ne 0 ]; then
        step "Rendszerkép építése — root jog kell (mmdebstrap, chroot)"
        sudo "$BUILD_DIR/fusion-build" rootfs
    else
        step_rootfs
    fi
}

# shellcheck disable=SC2016  # a $1-et az mmdebstrap helyettesíti be a hookokban
step_rootfs() {
    [ "$(id -u)" -eq 0 ] || die "a 'rootfs' lépéshez root kell:  sudo build/fusion-build rootfs  (vagy: build/fusion-build all)"
    need mmdebstrap mkfs.erofs chroot
    local owner="${SUDO_USER:-root}"
    local work="$OUT_DIR/rootfs-work" tree img pkgs
    tree="$work/tree"; img=$(rootfs_img)
    mkdir -p "$OUT_DIR"
    rm_work "$work"; mkdir -p "$work"
    rm -f "$img.inputs"

    # a gyári kernelmodulok (NVIDIA) a rögzített kernelhez — ha hiányoznak, most fordulnak
    nvidia_ko_ready || step_drivers
    # a Fúzió Windows Runtime motorja (Wine, WoW64) — ha még nincs kész, most fordul
    wine_ready || step_wine
    # a Windows rendszer-ICU-ja (Qt 6-os programok, pl. LightBurn 2.2) — ha még nincs kész, most fordul
    icu_ready || step_icu
    # M5: Klipper + Moonraker futtatókörnyezet — ha még nincs kész, most készül
    printer_ready || step_printer
    # 0.0.93: a Fusion Core C++-prototípusa (fusiond-cpp + Fusion.Core QML-modul) — ha még nincs kész, most fordul
    core_ready || step_core

    # a rögzített NVIDIA csomagok helyi .deb fájlként (a forráscsomag nem kerül a képbe)
    local -a nvinc=()
    local line n path
    nvidia_disabled || for line in $NVIDIA_DEBS; do
        IFS='|' read -r n path _ <<<"$line"
        [ "$n" = "$NVIDIA_SOURCE_PKG" ] && continue
        [ -r "$(nvidia_debs_dir)/${path##*/}" ] || die "hiányzik: ${path##*/} — előbb: build/fusion-build fetch"
        nvinc+=("--include=$(nvidia_debs_dir)/${path##*/}")
    done

    pkgs=$(sed -e 's/#.*//' -e "s/@KERNEL_ABI@/$KERNEL_ABI/" "$FUSION_ROOT/rootfs/packages.list" | tr -s ' \n' ',' | sed 's/^,//; s/,$//')

    step "Rendszerkép: Ubuntu 24.04 (noble) minbase + Fúzió csomagok"
    info "tükör: $ROOTFS_MIRROR"
    FUSION_NVIDIA_KO=""; nvidia_disabled || FUSION_NVIDIA_KO=$(nvidia_ko_dir)
    FUSION_BASE_MODULES=$(sed -e 's/#.*//' "$KERNEL_BASE_MODULES_FILE" | tr -s ' \n' ' ')
    FUSION_WINE_BUILD=$(wine_out_dir); FUSION_WINE_ID=$(wine_build_id); FUSION_ICU_BUILD=$(icu_out_dir)
    FUSION_PRINTER_BUILD=$(printer_out_dir); FUSION_PRINTER_ID=$(printer_build_id)
    FUSION_WEBUI_DIR=$(webui_dir)
    FUSION_CORE_BUILD=$(core_out_dir)
    FUSION_MAINSAIL_CONFIG=$(printer_src_dir mainsail-config "$MAINSAIL_CONFIG_COMMIT")
    FUSION_FLUIDD_CONFIG=$(printer_src_dir fluidd-config "$FLUIDD_CONFIG_COMMIT")
    FUSION_EXTRA_ROOT="$CACHE_DIR/root"
    [ -d "$FUSION_EXTRA_ROOT/lib/modules/$KERNEL_ABI" ] || die "hiányzik a kicsomagolt kernel — előbb: build/fusion-build fetch"
    # 0.0.98: a build.conf KERNEL_MODULE_DIRS mappáinak minden modulja (általános hardvertámogatás: hőmérők, kártyaolvasó …)
    local kd dirmods=""
    for kd in ${KERNEL_MODULE_DIRS:-}; do
        [ -d "$FUSION_EXTRA_ROOT/lib/modules/$KERNEL_ABI/kernel/$kd" ] || die "nincs ilyen kernelmodul-mappa: $kd (KERNEL_MODULE_DIRS)"
        dirmods="$dirmods $(find "$FUSION_EXTRA_ROOT/lib/modules/$KERNEL_ABI/kernel/$kd" -name '*.ko*' -printf '%f\n' \
                             | sed 's/\.ko.*$//' | tr '\n' ' ')"
    done
    info "kernelmodul-mappák: ${KERNEL_MODULE_DIRS:-–} ($(echo $dirmods | wc -w) modul)"
    FUSION_BASE_MODULES="$FUSION_BASE_MODULES $dirmods"
    export FUSION_ROOT FUSION_VERSION FUSION_MILESTONE KERNEL_ABI FUSION_NVIDIA_KO NVIDIA_MODULES FUSION_BASE_MODULES FUSION_CORE_BUILD \
           FUSION_EXTRA_ROOT EXTRA_MODULES FIRMWARE_FILES FUSION_WINE_BUILD FUSION_WINE_ID FUSION_ICU_BUILD \
           FUSION_PRINTER_BUILD FUSION_PRINTER_ID FUSION_WEBUI_DIR WEBUI_ZIPS FUSION_MAINSAIL_CONFIG FUSION_FLUIDD_CONFIG
    mmdebstrap --mode=root --variant=minbase --arch=amd64 \
        --components=main,universe \
        --hook-dir=/usr/share/mmdebstrap/hooks/file-mirror-automount \
        --include="$pkgs" \
        "${nvinc[@]}" \
        --dpkgopt='path-exclude=/usr/share/doc/*' \
        --dpkgopt='path-include=/usr/share/doc/*/copyright' \
        --dpkgopt='path-exclude=/usr/share/man/*' \
        --dpkgopt='path-exclude=/usr/share/info/*' \
        --dpkgopt='path-exclude=/usr/share/lintian/*' \
        --dpkgopt='path-exclude=/usr/share/locale/*' \
        --dpkgopt='path-include=/usr/share/locale/hu/*' \
        --dpkgopt='path-include=/usr/share/locale/locale.alias' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvoptix.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-rtcore.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-ngx.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-cbl.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/nvidia/wine/*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-compiler.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-nvvm.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-opencl.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libnvidia-ptxjitcompiler.so*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libcuda.so*' \
        --dpkgopt='path-exclude=/usr/share/initramfs-tools/*' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libvulkan_asahi.so*' \
        --dpkgopt='path-exclude=/usr/share/vulkan/icd.d/asahi_icd*.json' \
        --dpkgopt='path-exclude=/usr/lib/x86_64-linux-gnu/libvulkan_gfxstream.so*' \
        --dpkgopt='path-exclude=/usr/share/vulkan/icd.d/gfxstream_vk_icd*.json' \
        --essential-hook='echo "keyboard-configuration keyboard-configuration/layoutcode string hu" | chroot "$1" debconf-set-selections' \
        --essential-hook='echo "keyboard-configuration keyboard-configuration/modelcode string pc105" | chroot "$1" debconf-set-selections' \
        --essential-hook='echo "console-setup console-setup/charmap47 select UTF-8" | chroot "$1" debconf-set-selections' \
        --customize-hook="bash \"$FUSION_ROOT/rootfs/customize.sh\" \"\$1\"" \
        noble "$tree" \
        "deb $ROOTFS_MIRROR noble main universe" \
        "deb $ROOTFS_MIRROR noble-updates main universe" \
        "deb $ROOTFS_SECURITY noble-security main universe"

    # a telepített csomagok listája (a rendszerkép "anyagjegyzéke")
    chroot "$tree" dpkg-query -W -f='${Package} ${Version}\n' | sort > "$OUT_DIR/rootfs.packages"
    local raw; raw=$(du -sm "$tree" | cut -f1)

    step "EROFS rendszerkép (lz4hc, csak olvasható)"
    rm -f "$img"
    mkfs.erofs -zlz4hc,12 -Eztailpacking -T0 -L FUSION_ROOT "$img" "$tree" >/dev/null
    local sz; sz=$(( $(stat -c %s "$img") / 1024 / 1024 ))
    [ "$sz" -lt "$SLOT_MIB" ] || die "a rendszerkép ($sz MiB) nem fér a slotba ($SLOT_MIB MiB)"
    chown "$owner": "$img" "$OUT_DIR/rootfs.packages" 2>/dev/null || true
    [ "$owner" != root ] && chown "$owner": "$OUT_DIR" 2>/dev/null || true
    printf 'kicsomagolva=%s MiB\nerofs=%s MiB\nslot=%s MiB\ncsomagok=%s\n' \
        "$raw" "$sz" "$SLOT_MIB" "$(wc -l < "$OUT_DIR/rootfs.packages")" > "$OUT_DIR/rootfs.size"
    chown "$owner": "$OUT_DIR/rootfs.size" 2>/dev/null || true
    rm_work "$work"
    # a bemenetek ujjlenyomata (a build közben fordított NVIDIA / Wine / nyomtató-kimenettel együtt)
    rootfs_inputs_hash > "$img.inputs"; chown "$owner": "$img.inputs" 2>/dev/null || true
    ok "kész: $img — ${sz} MiB tömörítve (kicsomagolva ${raw} MiB, $(wc -l < "$OUT_DIR/rootfs.packages") csomag), slot: ${SLOT_MIB} MiB"
}
