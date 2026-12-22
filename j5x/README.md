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

- `installer/`: TWRP installers. `j5flash.arm` is `j5flash.c` built static for
  ARM with zstd's single-file decoder.
- `builder/build-ios.sh`: makes the 11 iOS zips from your own iPhone10,3
  16.7.16 (20H392) IPSW.

## Making the iOS zips

This repository has no iOS files. On a Linux PC with 25 GB free:

    sudo apt install git cmake g++ libfuse3-dev fuse3 libbz2-dev zlib1g-dev \
        hfsprogs rsync zstd unzip python3 python3-venv kmod
    git clone -b j5x https://github.com/twrpguy/ios-j5xnlte-msm8916
    sudo ios-j5xnlte-msm8916/j5x/builder/build-ios.sh \
        iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw out

The zips contain Apple's software. Use them on your own phone and do not share
them. Flash all 11 in TWRP (this replaces userdata), then hackios-j5x-v1.0.zip.

The builder also makes the stock wallpaper fit: WallpaperKit only loads bundles
whose `logicalScreenClass` matches the screen or is `any`, and this IPSW has
none for 360x640 pt, which is why it was black.

Tested with `UML=` (User Mode Linux). Writing through the PC's own hfsplus
module runs the same scripts but has not been tested.

Status 2026-12-22 (v1.0): boots to the home screen. Touch, Home and volume keys,
apps, 4 cores at 998.4 MHz, 1280 MiB RAM and wallpaper work. No GPU, Wi-Fi,
Bluetooth or sound; the status bar is a red placeholder.
