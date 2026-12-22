#!/bin/bash
# populate.sh WORK HERE BOOTHASH: fill the HFS+ volume mounted at WORK/hfs.
set -euo pipefail
W=$1 HERE=$2 HASH=$3 D=$1/hfs
rsync -aH --numeric-ids --exclude-from="$W/exclude.txt" "$W/m/os/root/" "$D/"
mkdir -p "$D/private/preboot/Cryptexes/OS" "$D/private/preboot/Cryptexes/App"
rsync -aH --numeric-ids --exclude='*.symbols' "$W/m/sysos/root/" "$D/private/preboot/Cryptexes/OS/"
rsync -aH --numeric-ids "$W/m/appos/root/" "$D/private/preboot/Cryptexes/App/"
python3 "$HERE/prep.py" "$D" "$HASH"
rsync -rt --no-perms --no-owner --no-group "$W/wallpaper/" "$D/"
df -m "$D" | tail -1
sync
echo done > "$W/populate.state"
