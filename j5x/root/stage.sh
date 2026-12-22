set -e
cd /home/claude/ios
rsync -aH --numeric-ids --exclude-from=excl.txt m/os/root/ root/
mkdir -p root/private/preboot/Cryptexes/OS root/private/preboot/Cryptexes/App
rsync -aH --numeric-ids --exclude='*.symbols' m/sysos/root/ root/private/preboot/Cryptexes/OS/
rsync -aH --numeric-ids m/appos/root/ root/private/preboot/Cryptexes/App/
echo STAGED
