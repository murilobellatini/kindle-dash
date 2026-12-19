#!/bin/sh
# Name: Back up Kindle system
# Copies the small system partitions to the USB drive. Only reads them. Untested on a device.
out=/mnt/us/system-backup
mkdir -p "$out"
awk '$4 ~ /^mmcblk0(p[0-9]+|boot[0-9])$/ && $3 < 2097152 {print $4}' /proc/partitions | while read -r part; do
    echo "Copying $part"
    dd if="/dev/$part" of="$out/$part.img" bs=1M 2>/dev/null || echo "Could not copy $part"
done
cat /proc/partitions > "$out/partitions.txt"
(cd "$out" && md5sum ./*.img > checksums.md5)
sync
echo "Done: $out"
