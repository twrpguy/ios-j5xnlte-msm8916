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

ui "HackiOS boot files for Galaxy J5 2016"
BL=$(getprop ro.bootloader); DEV=$(getprop ro.product.device)
case "$BL $DEV" in *J510*|*j5x*) ;; *) die "not a J5 2016 (bootloader '$BL', device '$DEV')";; esac
CACHE=$(part cache CACHE) || die "no cache partition found"
BOOT=$(part boot BOOT) || die "no boot partition found"
CS=$(size "$CACHE"); [ "${CS:-0}" -ge 41943040 ] || die "cache is too small ($CS bytes)"

SD=""
for d in $R/sdcard1 $R/external_sd $R/sdcard; do [ -d "$d" ] && [ -w "$d" ] && { SD=$d; break; }; done
if [ -n "$SD" ]; then
  { echo "bootloader=$BL device=$DEV twrp=$(getprop ro.twrp.version)"
    for n in boot system userdata cache hidden recovery; do
      N=$(echo $n | tr a-z A-Z); p=$(part $n $N) && echo "$n $p $(size "$p")"; done
    cat /proc/partitions; ls -l $R/dev/block/bootdevice/by-name; free; } > "$SD/hackios-info.txt" 2>&1
  ui "Saved hackios-info.txt to $SD"
fi

ui "Writing boot files to cache..."
umount $R/cache 2>/dev/null
unzip -p "$ZIP" hackios-boot.ext2.gz | gzip -dc | dd of="$CACHE" bs=1048576 2>/dev/null
sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null
WANT=$(unzip -p "$ZIP" hackios-boot.md5)
GOT=$(dd if="$CACHE" bs=1048576 count=40 2>/dev/null | md5sum | cut -d' ' -f1)
[ "$WANT" = "$GOT" ] || die "cache did not verify, flash the zip again"
ui "Boot files written and verified."

if dd if="$BOOT" bs=1048576 count=1 2>/dev/null | grep -q lk2nd; then
  ui "lk2nd found in the boot partition: ready to test."
else
  ui "lk2nd is NOT in the boot partition."
  ui "Flash an lk2nd image to Boot before rebooting."
fi
for d in $R/sdcard1 $R/external_sd; do
  [ -d "$d" ] || continue
  L=""; for i in 1 2 3 4 5 6 7 8 9 10 11; do grep -qx "part$i" "$d/hackios-parts.txt" 2>/dev/null || L="$L $i"; done
  [ -n "$L" ] && ui "WARNING: iOS parts not flashed yet:$L"
  break
done
ui "Done. Reboot to System to start iOS."
exit 0
