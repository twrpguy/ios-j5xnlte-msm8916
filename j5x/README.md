# Samsung Galaxy J5 2016 (samsung,j5x / SM-J510FN)

Same SoC, eMMC controller, panel size and touch I2C bus as wt86047, so the
kernel is the WT86047 build plus `xnu/patches/04xx-j5x-*`, selected at run time
with the boot-arg `j5x=1`.

- `shim/`: XNU shim that first points the MDP pipe at 0x83200000 / RGB888, the
  state the Redmi 2 bootloader leaves and the kernel expects.
- `mkj5dtb.py`: minimal device tree for lk2nd (starts cpu1-3 via spin table).
- `build.sh KERNEL test|ios OUTDIR`: builds the ext2 image lk2nd boots through
  `extlinux.conf`; it goes on the `cache` partition. Needs `shim/out/Image`.
- `ist3038c_test.c`: host test of the touch driver against a simulated chip.

- `installer/`: TWRP installers. `root/`: scripts that turn an iPhone10,3
  16.7.16 IPSW into the HFS+ data image. They still have fixed paths.
- `wallpaper/`: makes the stock wallpaper fit a 360x640 pt screen. WallpaperKit
  only loads bundles whose `logicalScreenClass` matches the screen or is `any`;
  the iPhone X IPSW has none for 360x640, which is why it was black.

Status 2026-12-22 (v1.0): boots to the home screen. Touch, Home and volume keys,
apps, 4 cores at 998.4 MHz, 1280 MiB RAM and wallpaper work. No GPU, Wi-Fi,
Bluetooth or sound; the status bar is a red placeholder.
