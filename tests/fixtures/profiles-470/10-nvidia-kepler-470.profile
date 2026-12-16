# 0.0.89 óta NEM része a rendszerképnek (a 7.0-s kernelhez nincs 470-es driver; István döntése 2026-12-16) — itt csak
# a hwprobe-tesztekhez van (tests/hwprobe-test.sh: modulparaméterek, újratöltés, Xorg-modulútvonal). Visszahozás:
# build.conf NVIDIA_ENABLE=1, legfeljebb 6.11-es kernel, és ez a fájl vissza a hardware/profiles/ alá.
# NVIDIA Kepler GPU-k a 470-es legacy driverrel — 0.0.86 óta TARTALÉK: a Nouveau-profil (priority 9) nyer;
# ez az indítómenü „tartalék: NVIDIA 470” bejegyzésével (fusion.display.profile=nvidia-kepler-470) választható.
# Új Kepler kártya támogatása: az eszközazonosítót a match.device listához kell adni.
#   0x0ff6  Quadro K1100M (GK107GLM) — HP ZBook 15 G2
id = nvidia-kepler-470
name = NVIDIA Kepler (470 legacy driver)
priority = 10
match.class = 0x0300 0x0302
match.vendor = 0x10de
match.device = 0x0ff6
display.driver = nvidia-470
display.server = x11
display.kernel_modules = nvidia nvidia-modeset nvidia-drm
# KMS az nvidia-drm-en keresztül — ZBookon mérve (2026-09-27): modeset=Y, GL 4.6, Vulkan 1.2.175.
# KMS nélkül (nvidia-drm.modeset=0) is teljes gyorsítás; a KMS kell a root nélküli Xorg-hoz.
# Altatás (0.0.56): a driver saját (kernel) altatási útja, videómemória-mentés NÉLKÜL.
# A 0.0.54-ben bevezetett út (NVreg_PreserveVideoMemoryAllocations + nvidia-suspend/-resume, /proc/driver/nvidia/suspend)
# a ZBookon mérve (0.0.55 hibajelentés, 2026-10-20) a 470-es driverrel modeset=1 mellett beragad: az nvidia-modeset szál
# blokkol, a gép nem alszik el, ébren marad sötét kijelzővel. A szolgáltatásokat a kép maszkolja (rootfs/customize.sh).
display.module_options = nvidia-drm:modeset=1
display.xorg_driver = nvidia
display.xorg_module_path = /usr/lib/x86_64-linux-gnu/nvidia/xorg
# root-jog nélküli Xorg — ZBookon mérve (2026-09-27): az Xorg a fusion felhasználóként fut,
# a renderer a Quadro K1100M. Tartalék a boot menüben: „mérés: Xorg root-joggal”.
display.xorg_root_rights = auto
gl.max = 4.6
vulkan.max = 1.2
# a munkamenet csak az NVIDIA Vulkan-ICD-jét látja (0.0.84: a képben a Mesa Vulkan-meghajtói is ott vannak —
# nélküle a programok a lavapipe szoftveres eszközét is megtalálnák); az xinitrc exportálja (VK_DRIVER_FILES)
session.vk_icd = nvidia_icd.json
requires_sole_adapter = yes
hint.multi_adapter = Több grafikus adapter látható. Ehhez a profilhoz a BIOS-ban ki kell kapcsolni a Hybrid Graphics opciót (diszkrét mód).
# kompozitor (0.0.87, picom: lekerekített sarkok, árnyék): GPU-val (OpenGL)
session.compositor = glx
