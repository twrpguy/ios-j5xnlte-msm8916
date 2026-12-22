#!/sbin/sh
# HackiOS J5 2016 - boot files. Writes ONLY the cache partition.
OUTFD=$2; ZIP=$3; R="${TESTROOT:-}"
ui() { echo "ui_print $1" >> /proc/self/fd/$OUTFD; echo "ui_print" >> /proc/self/fd/$OUTFD; }
die() { ui "ERROR: $1"; ui "Nothing else was changed."; exit 1; }
part() {
  for d in $R/dev/block/bootdevice/by-name $R/dev/block/platform/*/by-name $R/dev/block/platform/*/*/by-name $R/dev/block/by-name; do
    for n in $1 $2; do [ -e "$d/$n" ] && { readlink -f "$d/$n"; return 0; }; done
  done; return 1; }
size() { blockdev --getsize64 "$1" 2>/dev/null || { b=$(basename "$1"); echo $(( $(cat /sys/class/block/$b/size) * 512 )); }; }

ui "HackiOS v1.0 for Galaxy J5 2016"
BL=$(getprop ro.bootloader); DEV=$(getprop ro.product.device)
case "$BL $DEV" in *J510*|*j5x*) ;; *) die "not a J5 2016 (bootloader '$BL', device '$DEV')";; esac
CACHE=$(part cache CACHE) || die "no cache partition found"
BOOT=$(part boot BOOT) || die "no boot partition found"
CS=$(size "$CACHE"); [ "${CS:-0}" -ge 41943040 ] || die "cache is too small ($CS bytes)"

if dd if="$BOOT" bs=1048576 count=1 2>/dev/null | grep -q lk2nd; then :; else
  die "lk2nd is not in the boot partition. Flash lk2nd to Boot first, then this zip."
fi
ui "Writing boot files to cache..."
umount $R/cache 2>/dev/null
unzip -p "$ZIP" hackios-boot.ext2.gz | gzip -dc | dd of="$CACHE" bs=1048576 2>/dev/null
sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null
WANT=$(unzip -p "$ZIP" hackios-boot.md5)
GOT=$(dd if="$CACHE" bs=1048576 count=40 2>/dev/null | md5sum | cut -d' ' -f1)
[ "$WANT" = "$GOT" ] || die "cache did not verify, flash the zip again"
ui "Boot files written and verified."

ui "Needs iOS 16.7.16 for this port on the data partition."
ui "Done. Reboot to System to start iOS."
exit 0
