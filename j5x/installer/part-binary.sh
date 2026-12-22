#!/sbin/sh
# HackiOS J5 2016 - writes one part of iOS to userdata.
OUTFD=$2; ZIP=$3; PART=@N@; R="${TESTROOT:-}"; NEED=12138295296
ui() { echo "ui_print $1" >> /proc/self/fd/$OUTFD; echo "ui_print" >> /proc/self/fd/$OUTFD; }
die() { ui "ERROR: $1"; exit 1; }
part() {
  for d in $R/dev/block/bootdevice/by-name $R/dev/block/platform/*/by-name $R/dev/block/platform/*/*/by-name $R/dev/block/by-name; do
    for n in $1 $2; do [ -e "$d/$n" ] && { readlink -f "$d/$n"; return 0; }; done
  done; return 1; }
size() { blockdev --getsize64 "$1" 2>/dev/null || { b=$(basename "$1"); echo $(( $(cat /sys/class/block/$b/size) * 512 )); }; }
ui "HackiOS for Galaxy J5 2016 - part $PART of 11"
BL=$(getprop ro.bootloader); DEV=$(getprop ro.product.device)
case "$BL $DEV" in *J510*|*j5x*) ;; *) die "not a J5 2016 (bootloader '$BL', device '$DEV')";; esac
case "$ZIP" in /data/*|/sdcard/*|/emulated/*|/storage/emulated/*) die "this zip is in internal storage, which iOS replaces. Put it on the SD card.";; esac
D=$(part userdata USERDATA) || die "no userdata partition found"
S=$(size "$D"); [ "$S" = "$NEED" ] || die "userdata is $S bytes, expected $NEED"
for m in $R/sdcard $R/data/media $R/data; do umount "$m" 2>/dev/null; done
grep -q "^$D " /proc/mounts && umount -l $R/data 2>/dev/null
T=$R/tmp/j5flash; unzip -p "$ZIP" j5flash > "$T" && chmod 755 "$T" || die "cannot unpack the flasher"
ui "Writing to the data partition, this takes a few minutes..."
unzip -p "$ZIP" part.zst | "$T" "$D" "$OUTFD" || die "part $PART was not installed. Flash it again."
for d in $R/sdcard1 $R/external_sd; do
  [ -d "$d" ] && [ -w "$d" ] || continue
  F="$d/hackios-parts.txt"; touch "$F"; grep -qx "part$PART" "$F" || echo "part$PART" >> "$F"
  L=""; for i in 1 2 3 4 5 6 7 8 9 10 11; do grep -qx "part$i" "$F" || L="$L $i"; done
  [ -n "$L" ] && ui "Still to flash:$L" || ui "All 11 parts are installed. Now flash the boot zip."
  break
done
exit 0
