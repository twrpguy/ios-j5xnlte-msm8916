#!/bin/bash
# Make the HackiOS data image for the Galaxy J5 2016 from your own copy of
# Apple's iOS 16.7.16 IPSW for the iPhone X (iPhone10,3 / iPhone10,6, 20H392).
#
#   sudo j5x/builder/build-ios.sh iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw OUTDIR
#
# OUTDIR gets 11 TWRP zips (about 3.7 GB together). They contain Apple's
# software: use them on your own phone, do not share them.
#
# Needs an x86-64 or arm64 Linux PC, root, 25 GB free, and (Debian/Ubuntu):
#   apt install git cmake g++ libfuse3-dev fuse3 libbz2-dev zlib1g-dev \
#               hfsprogs rsync zstd unzip python3 python3-venv kmod
# The running kernel must have the hfsplus module (Ubuntu: linux-modules-extra).
# Without it, set UML=/path/to/linux, a User Mode Linux 6.6 binary built with
# CONFIG_HFSPLUS_FS, CONFIG_HOSTFS and CONFIG_BLK_DEV_UBD.
set -euo pipefail
SIZE=12138295296          # exactly the J5's usable userdata (the 16 GB model)
BUILD=20H392
APFS_FUSE=66b86bd525e8cb90f9012543be89b1f092b75cf3

die() { echo "ERROR: $*" >&2; exit 1; }
say() { echo; echo "== $*"; }
[ $# = 2 ] || { sed -n '2,/^set -/{/^set -/d;s/^# \{0,1\}//p}' "$0"; exit 2; }
IPSW=$(realpath "$1"); [ -f "$IPSW" ] || die "no such file: $1"
mkdir -p "$2"; OUT=$(realpath "$2"); HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
UML=${UML:-}
[ "$(id -u)" = 0 ] || die "run this with sudo (it keeps Apple's file owners)"
case "$OUT" in *[[:space:],]*) die "OUTDIR must not contain spaces or commas";; esac
miss=; for t in git cmake g++ cc fusermount3 mkfs.hfsplus fsck.hfsplus rsync zstd unzip python3; do command -v $t >/dev/null || miss="$miss $t"; done
[ -z "$miss" ] || die "missing tools:$miss (see the top of this script)"
if [ -z "$UML" ]; then
	grep -qw hfsplus /proc/filesystems || modprobe hfsplus 2>/dev/null || die "this kernel has no hfsplus support (Ubuntu: apt install linux-modules-extra-\$(uname -r))"
else
	UML=$(realpath "$UML"); [ -x "$UML" ] || die "UML is not a program: $UML"
fi
W=$OUT/work; mkdir -p "$W"
FREE=$(( $(df -P --block-size=1048576 "$W" | awk 'NR==2{print $4}') )); [ $FREE -ge ${MIN_FREE_MIB:-25000} ] || die "need 25 GB free in $OUT, there are $((FREE / 1024)) GB"

cleanup() {
	mountpoint -q "$W/hfs" && umount "$W/hfs"
	for v in os sysos appos; do mountpoint -q "$W/m/$v" && fusermount3 -u "$W/m/$v"; done
	return 0
}
trap cleanup EXIT
cleanup

say "1/7 Checking the IPSW"
unzip -p "$IPSW" BuildManifest.plist > "$W/BuildManifest.plist" || die "this is not an IPSW"
NAMES=$(python3 - "$W/BuildManifest.plist" $BUILD <<'PY'
import plistlib, sys
m = plistlib.load(open(sys.argv[1], 'rb'))
if m['ProductBuildVersion'] != sys.argv[2] or 'iPhone10,3' not in m['SupportedProductTypes']:
    sys.exit('ERROR: this is iOS %s (%s) for %s. This port needs 16.7.16 (%s) for iPhone10,3.' % (
        m['ProductVersion'], m['ProductBuildVersion'], ', '.join(m['SupportedProductTypes']), sys.argv[2]))
b = [x for x in m['BuildIdentities'] if x['Info']['DeviceClass'] == 'd22ap'][0]['Manifest']
print(*(b[k]['Info']['Path'] for k in ('OS', 'Cryptex1,SystemOS', 'Cryptex1,AppOS')))
PY
) || exit 1
read -r OS SYSOS APPOS <<< "$NAMES"

say "2/7 Unpacking the system images (7.5 GB)"
for p in os:$OS sysos:$SYSOS appos:$APPOS; do
	unzip -p "$IPSW" "${p#*:}" > "$W/${p%%:*}.dmg" || die "the IPSW is damaged, download it again"
done

say "3/7 Building the APFS reader"
if [ ! -x "$W/apfs-fuse/build/apfs-fuse" ]; then
	[ -d "$W/apfs-fuse/.git" ] || git clone -q https://github.com/sgan81/apfs-fuse "$W/apfs-fuse"
	git -C "$W/apfs-fuse" checkout -q $APFS_FUSE; git -C "$W/apfs-fuse" submodule -q update --init
	{ cmake -S "$W/apfs-fuse" -B "$W/apfs-fuse/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 &&
	  cmake --build "$W/apfs-fuse/build" -j"$(nproc)" --target apfs-fuse; } > "$W/apfs-build.log" 2>&1 || die "apfs-fuse did not build, see $W/apfs-build.log"
fi
for v in os sysos appos; do
	mkdir -p "$W/m/$v"; "$W/apfs-fuse/build/apfs-fuse" "$W/$v.dmg" "$W/m/$v" >/dev/null; [ -d "$W/m/$v/root" ] || die "cannot read $v.dmg"
done

say "4/7 Preparing the wallpaper and the list of files to leave out"
[ -x "$W/venv/bin/python" ] || python3 -m venv "$W/venv"
"$W/venv/bin/python" -c 'import PIL, numpy, pillow_heif' 2>/dev/null || "$W/venv/bin/pip" -q install pillow numpy pillow-heif || die "pip could not install the picture tools"
"$W/venv/bin/python" "$HERE/wallpaper.py" "$W/m/os/root" "$W/wallpaper"
python3 "$HERE/exclude.py" "$W/m/os/root" "$W/exclude.txt"
HASH=$(python3 "$REPO/tools/mkadt.py" --print-hash | awk 'END{print $NF}'); [ ${#HASH} = 96 ] || die "mkadt.py gave no boot hash"

say "5/7 Writing the iOS disk image (this is the long part)"
IMG=$W/ios.img; : > "$IMG"; truncate -s $SIZE "$IMG"; mkfs.hfsplus -s -v iOSRoot "$IMG" >/dev/null
mkdir -p "$W/hfs"; echo no > "$W/populate.state"
if [ -z "$UML" ]; then
	mount -t hfsplus -o loop,force "$IMG" "$W/hfs"
	bash "$HERE/populate.sh" "$W" "$HERE" "$HASH"
	umount "$W/hfs"
else
	cat > "$W/uml-init" <<EOT
#!/bin/bash
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mount -t proc proc /proc 2>/dev/null
{ mount -t hfsplus -o force /dev/ubda "$W/hfs" && bash "$HERE/populate.sh" "$W" "$HERE" "$HASH" && umount "$W/hfs" && echo unmounted; } > "$W/uml.log" 2>&1
sync
echo o > /proc/sysrq-trigger
while :; do :; done
EOT
	chmod +x "$W/uml-init"
	"$UML" mem=1024M root=/dev/root rootfstype=hostfs rootflags=/ rw ubd0="$IMG" init="$W/uml-init" con=null con0=fd:0,fd:1 </dev/null > "$W/uml-console.log" 2>&1 || true
	cat "$W/uml.log"; grep -qx unmounted "$W/uml.log" || die "User Mode Linux failed, see $W/uml-console.log"
fi
grep -qx done "$W/populate.state" || die "the image was not finished"

say "6/7 Checking the image"
ok=; for i in 1 2 3 4; do
	fsck.hfsplus -fy "$IMG" > "$W/fsck.log" 2>&1 || true
	grep -q 'appears to be OK' "$W/fsck.log" && { ok=1; break; }
done
[ -n "$ok" ] || die "the image did not pass its check, see $W/fsck.log"
tail -1 "$W/fsck.log"
cleanup
rm -f "${W:?}/os.dmg" "${W:?}/sysos.dmg" "${W:?}/appos.dmg"

say "7/7 Making the 11 zips"
python3 "$HERE/pack.py" "$IMG" "$OUT" "$REPO/j5x/installer"
say "Done: $OUT"
echo "Copy the 11 zips to the SD card, flash them in TWRP in any order, then flash hackios-j5x-v1.1.zip."
echo "You can delete the folder $W."
