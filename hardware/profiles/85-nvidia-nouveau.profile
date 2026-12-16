# NVIDIA — nyílt forrású Nouveau driver; 0.0.86 óta az ALAPÉRTELMEZETT minden NVIDIA kártyára (priority 9 — a 10-es
# 470-es profil elé kerül). Döntés (István, 2026-12-15) a 0.0.84 mérése alapján (docs/W6-gpu-meres.md): Nouveau 0a
# órajelen OpenGL 60%, Vulkan 26% a 470-hez képest, de a mindennapi programok (LightBurn, SolidCraft, Firefox 4K,
# altatás) rendben; a SolidCraft hengerpalástját csak a Nouveau rajzolja hibátlanul. 0.0.89 óta (7.0-s kernel) az
# EGYETLEN NVIDIA-profil: a 470-es zárt driver kikerült a képből (tests/fixtures/profiles-470/).
# A fájlnév (85-…) a régi sorrendből maradt; a választást a priority dönti el.
id = nvidia-nouveau
name = NVIDIA (Nouveau, nyílt forrású driver)
priority = 9
match.class = 0x0300 0x0302
match.vendor = 0x10de
match.device = *
display.driver = nouveau
display.server = x11
display.kernel_modules = nouveau
display.xorg_driver = modesetting
gl.max = mesa
vulkan.max = mesa
# Vulkan: csak az NVK (a lavapipe szoftveres eszköze ne jelenjen meg a programoknak)
session.vk_icd = nouveau_icd.json
# GPU-órajel a bootkor (fusion-gpu-clock.service; ébredés után újra): a legfelső alatti legmagasabb szint.
# Kepleren a legfelső (0f) memória-átállítása a mérésben az X összeomlását okozta (0.0.85), a 0a stabil volt.
# A GSP-s (Turing+) kártyáknak nincs pstate fájljuk — ott nem történik semmi. Kézzel: fusion-admin gpu pstate …
gpu.pstate = below-top
requires_sole_adapter = yes
hint.multi_adapter = Több grafikus adapter látható. Ehhez a profilhoz a BIOS-ban ki kell kapcsolni a Hybrid Graphics opciót (diszkrét mód).
# kompozitor (0.0.87, picom: lekerekített sarkok, árnyék): GPU-val (OpenGL)
session.compositor = glx
