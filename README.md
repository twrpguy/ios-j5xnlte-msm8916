# HackiOS for the Samsung Galaxy J5 2016

Native iOS 16.7.16 (XNU 8796) on the SM-J510FN (`j5x`, Qualcomm MSM8916). It is
not an emulator: Apple's open source kernel, with patches, runs directly on the
phone and starts the iOS userland.

This is a port of [HackiOS for the Redmi 2](https://github.com/spasmodiczz/ios-redmi2-msm8916)
by spasmodiczz. The original README is in [docs/README-redmi2.md](docs/README-redmi2.md).

**Unstable research software. This repository has no iOS files.**

## Status (v1.0)

| | |
| --- | --- |
| ✅ Working | Home screen, apps, touch, Home and volume buttons, all 4 CPU cores at 998 MHz, 1280 MB RAM, wallpaper |
| ❓ Not tested | Battery %, charging, brightness, App Store, Apple ID |
| ❌ Not working | GPU (the CPU draws everything, so it is slow), Wi-Fi, Bluetooth, sound |
| 🔴 Known bug | The status bar is a red placeholder |

## What you need

- SM-J510FN with 2 GB RAM and 16 GB storage
- lk2nd in the `boot` partition and TWRP in `recovery`
- An SD card with about 4 GB free
- A Linux PC with 25 GB free, to make the iOS zips
- Apple's IPSW `iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw` (iPhone X)

## Install

**This erases everything in `userdata`.** It also replaces `cache` and the first
16 MB of `system`, which holds the kernel log.

1. Make the 11 iOS zips on the Linux PC:

   ```
   sudo apt install git cmake g++ libfuse3-dev fuse3 libbz2-dev zlib1g-dev \
       hfsprogs rsync zstd unzip python3 python3-venv kmod
   git clone -b j5x https://github.com/twrpguy/ios-j5xnlte-msm8916
   sudo ios-j5xnlte-msm8916/j5x/builder/build-ios.sh \
       iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw out
   ```

2. Copy the 11 zips and `hackios-j5x-v1.0.zip` to the SD card.
3. Flash all 11 iOS zips in TWRP, in any order, then `hackios-j5x-v1.0.zip`.
4. Reboot. The first boot took about 40 minutes, later ones about 10.

The iOS zips contain Apple's software. Use them on your own phone and do not
share them.

The builder was tested with User Mode Linux (`UML=`). The normal way, through the
PC's own hfsplus module, runs the same scripts but has not been tested yet.

## Using it

- **Restart:** hold Home + Volume Down for 5 seconds. This saves iOS's files
  first, so use it instead of pulling the battery.
- **Heat:** nothing slows the CPU down when it gets hot. Turn the phone off if it
  is too hot to hold.

## More

- [j5x/README.md](j5x/README.md): how the J5 port works and how to build it
- [xnu/patches](xnu/patches): the kernel patches; `04xx-j5x-*` are for the J5
- [docs/README-redmi2.md](docs/README-redmi2.md): the original port's notes
