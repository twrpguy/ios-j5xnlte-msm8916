#!/bin/bash
# build.sh <kernel mach-o> <test|ios> <outdir>
set -euo pipefail
K=$(realpath "$1"); MODE=$2; mkdir -p "$3"; O=$(realpath "$3"); H=$(cd "$(dirname "$0")" && pwd); T=$O/tools
rm -rf "$T"; cp -r $H/../tools "$T"
sed -i 's/^FB_BASE = 0x83000000/FB_BASE = 0x83200000/' "$T/mkadt.py"; grep -q 'FB_BASE = 0x83200000' "$T/mkadt.py"
# 1280 MiB for iOS (0x98000000-0xE8000000). In QEMU this kernel boots with up to
# 0x54000000 and panics in kmem_range_init from 0x56000000.
sed -i 's/^MEM_SIZE = 0x28000000/MEM_SIZE = 0x50000000/' "$T/mkadt.py"; grep -q '^MEM_SIZE = 0x50000000' "$T/mkadt.py"
C="debug=0x14e serial=3 disable_kprintf_output=0 sweetfb_native=1 sweetfb_hz=30 sweetfb_stayon=1 sweethidtest=60 sweetcpufreq=0 sweetbattery=0 unentitled_ios_sim_launch=1 launchd_unsecure_cache=1 wdt=-1 wdt_test=no_user_checkin ignition_level=1 -v keepsyms=1 wt86047 j5x=1"
export SWEET_FB_PANEL=720x1280@0
if [ $MODE = test ]; then export SWEET_CPUS=4; C="$C cpus=4 wtsec=1 rd=md0"
else export SWEET_CPUS=4; C="$C sweetfb_noconsole=1 cpus=4 wtsec=1 sweetlog=1 rd=emmcroot0 emmcrw=1 rootrw=1 sweetemu=3 sweetsync=300 sweetsync_every=60"; fi
[ ${#C} -lt 607 ] || { echo "cmdline too long ${#C}"; exit 1; }
clang -target arm64-apple-ios16.0 -c "$T/santoni-init.S" -o $O/init.o; (cd "$T" && python3 mkinit.py $O/init.o $O/init.macho)
python3 "$T/mkadt.py" $O/j5x.adt --native
python3 "$T/mkpayload.py" "$K" $O/j5x.adt $O/payload.bin --cmdline "$C" --ramdisk $O/init.macho
# lk2nd ends the initrd at 0x83200000; keep real data clear of the early console at 0x831FA400
truncate -s +65536 $O/payload.bin
python3 $H/mkj5dtb.py $O/j5x.dtb
rm -rf $O/fs; mkdir -p $O/fs/extlinux; cp $H/shim/out/Image $O/fs/shim; cp $O/payload.bin $O/fs/xnu; cp $O/j5x.dtb $O/fs/
printf 'default hackios\nlabel hackios\n  linux /shim\n  initrd /xnu\n  fdt /j5x.dtb\n  append lk2nd.spin-table=force\n' > $O/fs/extlinux/extlinux.conf
rm -f $O/hackios-boot.ext2; mke2fs -q -t ext2 -b 4096 -O none,filetype,sparse_super -L hackios -d $O/fs $O/hackios-boot.ext2 40M
e2fsck -fn $O/hackios-boot.ext2 | tail -1; debugfs -R 'ls -l /' $O/hackios-boot.ext2 2>/dev/null; echo "cmdline ${#C}"
