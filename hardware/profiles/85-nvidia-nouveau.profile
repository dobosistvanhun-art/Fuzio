# NVIDIA — nyílt forrású Nouveau driver (mérési / tartalék út, 0.0.30).
# Automatikusan nem választódik: a Keplerre a 10-es (470) profil nyer; a ZBookon a boot menü
# „mérés: Nouveau” bejegyzése kéri kézzel (fusion.display.profile=nvidia-nouveau).
# Keplernél órajel-állítás (reclocking) nélkül a teljesítmény töredék — a mérés éppen ezt nézi.
# 0.0.84: Vulkan az NVK-val (Mesa, mesa-vulkan-drivers; Kepler: Vulkan 1.2); órajel kézzel:
# sudo -n /usr/lib/fusion/bin/fusion-admin gpu pstate list|set <szint>|auto; mérés: fusion-gpumeasure.
id = nvidia-nouveau
name = NVIDIA (Nouveau, nyílt forrású driver)
priority = 85
match.class = 0x0300 0x0302
match.vendor = 0x10de
match.device = *
display.driver = nouveau
display.server = x11
display.kernel_modules = nouveau
display.xorg_driver = modesetting
gl.max = mesa
vulkan.max = mesa
