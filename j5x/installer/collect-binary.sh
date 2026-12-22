#!/sbin/sh
# HackiOS J5 2016 - saves the kernel log and the phone's Wi-Fi firmware to the SD card.
# Every partition is only read (mounted read-only, no journal replay).
OUTFD=$2; R="${TESTROOT:-}"
ui() { echo "ui_print $1" >> /proc/self/fd/$OUTFD; echo "ui_print" >> /proc/self/fd/$OUTFD; }
part() { for d in $R/dev/block/bootdevice/by-name $R/dev/block/platform/*/by-name $R/dev/block/platform/*/*/by-name $R/dev/block/by-name; do
  for n in $1 $(echo $1 | tr a-z A-Z); do [ -e "$d/$n" ] && { readlink -f "$d/$n"; return; }; done; done; }
ui "HackiOS: collecting log and Wi-Fi files"
SD=
for d in $R/sdcard1 $R/external_sd; do [ -d "$d" ] && [ -w "$d" ] && { SD=$d; break; }; done
[ -n "$SD" ] || { ui "ERROR: no SD card"; exit 1; }
W=$SD/hackios-collect; rm -rf "$W"; mkdir -p "$W/fw" || { ui "ERROR: cannot write to the SD card"; exit 1; }
S=$(part system)
if [ -n "$S" ]; then dd if="$S" of="$W/log.bin" bs=512 count=32769 2>/dev/null && ui "Kernel log: saved"; else ui "Kernel log: no system partition"; fi
M=$R/tmp/hkmnt; mkdir -p $M
for p in apnhlos modem persist; do
  B=$(part $p); [ -n "$B" ] || { echo "$p: none" >> $W/info.txt; continue; }
  T=vfat; O=ro; [ $p = persist ] && { T=ext4; O=ro,noload; }
  if mount -t $T -o $O "$B" $M 2>>$W/info.txt; then
    { echo "== $p $B"; find $M -type f | grep -iE 'wcnss|wlan'; } >> $W/info.txt
    mkdir -p $W/fw/$p
    find $M -type f | grep -iE 'wcnss|wlan' | while read f; do cp "$f" $W/fw/$p/; done
    umount $M
  else echo "$p: mount failed" >> $W/info.txt; fi
done
N=$(find $W/fw -type f | wc -l); ui "Wi-Fi files found: $N"
if (cd $SD && tar -cf - hackios-collect | gzip > hackios-collect.tar.gz) && gzip -t $SD/hackios-collect.tar.gz; then
  rm -rf "$W"; sync; ui "Saved hackios-collect.tar.gz to the SD card. Send it to Claude."; exit 0
fi
ui "ERROR: could not write the file (SD card full?)"; exit 1
