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

Status 2026-12-22: the kernel boots to PID 1 from a RAM disk and reads eMMC.
