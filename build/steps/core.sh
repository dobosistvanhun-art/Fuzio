# shellcheck shell=bash
# core — a Fusion Core C++-prototípusa (0.0.93): fusiond-cpp + a Fusion.Core QML-modul, build-chrootban fordítva
# (noble, Qt 6.4 — ugyanaz, mint a rendszerképé, így a QML-modul a PyQt6-os programokba is betölthető).
# A Python-változat (desktop/core/fusiond.py) fordítás nélkül kerül a képbe.

CORE_BUILD_DEPS="build-essential,cmake,qt6-base-dev,qt6-declarative-dev"
CORE_BUILD_REV=1

core_build_id() {
    local h
    h=$( { cat "$FUSION_ROOT"/desktop/core/cpp/*; printf '%s\n%s\n' "$CORE_BUILD_DEPS" "$CORE_BUILD_REV"; } \
        | sha256sum | cut -c1-12)
    printf 'core-%s' "$h"
}
core_out_dir() { printf '%s/core/%s' "$CACHE_DIR" "$(core_build_id)"; }
core_ready() { [ -r "$(core_out_dir)/BUILD-INFO" ] && [ -r "$(core_out_dir)/core.tar" ]; }

step_core() {
    [ "$(id -u)" -eq 0 ] || die "a 'core' lépéshez root kell:  sudo build/fusion-build core"
    need mmdebstrap chroot tar
    local owner="${SUDO_USER:-root}" out work
    out=$(core_out_dir); work="$OUT_DIR/core-work"
    step "Fusion Core C++-prototípus fordítása (build-chroot, Qt 6.4) — néhány perc"
    rm_work "$work"; mkdir -p "$work/src" "$work/result" "$OUT_DIR"
    cp -a "$FUSION_ROOT/desktop/core/cpp/." "$work/src/"
    mkdir -p "$work/dbus"; cp -a "$FUSION_ROOT/desktop/core/dbus/." "$work/dbus/"
    local jobs; jobs=$(nproc)
    cat > "$work/src/fusion-build.sh" <<EOF
#!/bin/sh
set -e
cmake -S /tmp/core/src -B /tmp/core/b -DCMAKE_BUILD_TYPE=Release > /tmp/core-cmake.log 2>&1 || { tail -n 40 /tmp/core-cmake.log; exit 1; }
make -C /tmp/core/b -j$jobs > /tmp/core-make.log 2>&1 || { tail -n 60 /tmp/core-make.log; exit 1; }
mkdir -p /tmp/core-inst/qml/Fusion/Core
strip --strip-unneeded /tmp/core/b/fusiond-cpp
install -m 0755 /tmp/core/b/fusiond-cpp /tmp/core-inst/fusiond-cpp
for f in qmldir fusioncoreplugin.qmltypes libfusioncoreplugin.so; do
    cp /tmp/core/b/qml/Fusion/Core/\$f /tmp/core-inst/qml/Fusion/Core/
done
strip --strip-unneeded /tmp/core-inst/qml/Fusion/Core/libfusioncoreplugin.so
EOF
    chmod +x "$work/src/fusion-build.sh"
    # shellcheck disable=SC2016  # a $1-et az mmdebstrap helyettesíti be
    mmdebstrap --mode=root --variant=minbase --arch=amd64 \
        --components=main,universe \
        --include="$CORE_BUILD_DEPS" \
        --dpkgopt='path-exclude=/usr/share/doc/*' \
        --dpkgopt='path-exclude=/usr/share/man/*' \
        --dpkgopt='path-exclude=/usr/share/locale/*' \
        --customize-hook="mkdir -p \"\$1/tmp/core\" && cp -a '$work/src' '$work/dbus' \"\$1/tmp/core/\"" \
        --customize-hook='chroot "$1" /tmp/core/src/fusion-build.sh' \
        --customize-hook="tar -C \"\$1/tmp/core-inst\" -cf '$work/result/core.tar' ." \
        noble "$work/chroot" \
        "deb $ROOTFS_MIRROR noble main universe" \
        "deb $ROOTFS_MIRROR noble-updates main universe" \
        "deb $ROOTFS_SECURITY noble-security main universe" \
        || die "a Fusion Core C++-prototípus fordítása nem sikerült (a hiba fent látszik)"
    rm -rf "$out"; mkdir -p "$out"
    cp "$work/result/core.tar" "$out/"
    printf 'core=%s\ndeps=%s\n' "$(core_build_id)" "$CORE_BUILD_DEPS" > "$out/BUILD-INFO"
    rm_work "$work"
    chown -R "$owner": "$CACHE_DIR/core" 2>/dev/null || true
    ok "kész: $out ($(du -k "$out/core.tar" | cut -f1) kB)"
}
