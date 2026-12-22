#!/bin/sh
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mount -t proc proc /proc 2>/dev/null
cd /home/claude/ios
{
mount -t hfsplus -o force /dev/ubda mnt && echo MOUNTED && grep ' /home/claude/ios/mnt ' /proc/mounts
rsync -aH --numeric-ids root/ mnt/; echo "rsync rc=$?"
df -m mnt; df -i mnt
find mnt -xdev | wc -l
ls -lan mnt/private/var/mobile/Library/Preferences | head -5; ls -lan mnt/sbin/launchd mnt/usr/lib/dyld
sync; umount mnt && echo UNMOUNTED
} > uml.out 2>&1
sync
echo o > /proc/sysrq-trigger
while :; do :; done
