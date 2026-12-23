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

Install steps and status are in the [main README](../README.md).

## Differences from the Redmi 2 port

- **Touch:** Imagis IST3038C instead of the Redmi's controller. Its interrupt
  only pulses, so the driver polls while a finger is down (`0400`, `0402`).
- **Memory:** 1280 MiB at 0x98000000 instead of 640. In QEMU this kernel starts
  with up to 1344 MiB and panics in `kmem_range_init` from 1376.
- **CPU clock:** lk2nd leaves the cores at 800 MHz. The shim starts the A53 PLL
  and moves them to 998.4 MHz, the top rate Linux uses without raising the
  voltage (`shim/cpuclk.c`).
- **Restart:** Home + Volume Down syncs the disk, then resets (`0403`).
- **Boot:** lk2nd loads the shim and kernel from an ext2 image on `cache`.

## Black wallpaper

WallpaperKit only loads wallpapers whose `logicalScreenClass` matches the screen
or is `any`. The iPhone X IPSW has 375x812, 393x852 and 430x932 pt, and this
screen is 360x640, so nothing matched. The builder marks the stock wallpaper
`any` and replaces its HEIC layers with one 720x1280 PNG.

## Status bar, Bluetooth and voices (v1.1)

- UIKit has no status bar for a 360x640 pt screen and draws a red
  `rdar://45025538` bar. It does read a class name from its own preference
  `UIStatusBarVisualProviderClassName` (`com.apple.UIKit`). The kernel writes that
  file before the first `cfprefsd` starts (`0405`), naming the design for iPhones
  with a Home button. Boot-arg `j5xbar=0` removes it.
- `bluetoothd` exits without its hardware and was restarted every 10 s. It is now
  marked `Disabled` in `launchd.plist`.
- Three speech synthesizer plug-ins threw at every launch, 36 times per boot. The
  kernel reports them as missing (`0405`, boot-arg `j5xtts=1` allows them).
