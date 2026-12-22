#!/sbin/sh
# HackiOS J5 2016 - copies the kernel log (start of the system partition) to the SD card. Reads only.
OUTFD=$2; R="${TESTROOT:-}"
ui() { echo "ui_print $1" >> /proc/self/fd/$OUTFD; echo "ui_print" >> /proc/self/fd/$OUTFD; }
ui "HackiOS log saver"
for d in $R/dev/block/bootdevice/by-name $R/dev/block/platform/*/by-name $R/dev/block/by-name; do for n in system SYSTEM; do [ -e "$d/$n" ] && S=$(readlink -f "$d/$n"); done; done
[ -n "$S" ] || { ui "ERROR: no system partition found"; exit 1; }
for d in $R/sdcard1 $R/external_sd; do
  [ -d "$d" ] && [ -w "$d" ] || continue
  if dd if="$S" bs=512 count=32769 2>/dev/null | gzip > "$d/hackios-log.gz" && [ -s "$d/hackios-log.gz" ]; then sync; ui "Saved hackios-log.gz to the SD card. Send it to Claude."; exit 0; fi
done
ui "ERROR: could not write to the SD card"; exit 1
