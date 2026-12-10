# PotatoOS

PotatoOS is a Debian 13 (Trixie) desktop distribution project designed for VirtualBox first.

## Desktop apps

- Windows-inspired GNOME desktop
- Potato Browser launcher (Chromium)
- PotatoPtimizer safe maintenance utility
- Notes (GNOME Text Editor)
- LibreOffice Writer, Calc and Impress
- System Monitor (task/process manager)

## Build the installer ISO

On a Debian 13 or Ubuntu build machine:

```bash
sudo apt update
sudo apt install -y live-build debootstrap squashfs-tools xorriso   isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin
git clone https://github.com/2122pspblore-dev/PotatoOS.git
cd PotatoOS
sudo ./scripts/build-iso.sh
```

The generated ISO is placed in `build/`. Attach it to a new VirtualBox VM and install PotatoOS to its virtual disk.

## Suggested VirtualBox settings

- Type: Linux
- Version: Debian (64-bit)
- Memory: 4096 MB minimum (6144 MB recommended)
- CPUs: 2 minimum (4 recommended)
- Virtual disk: 40 GB dynamically allocated
- Graphics: VMSVGA, 128 MB video memory

## Export an installed VM to OVA

After installing PotatoOS and shutting down the VM:

```bash
./scripts/export-ova.sh "PotatoOS"
```

The script exports `PotatoOS.ova` into `dist/`. It requires Oracle VirtualBox and `VBoxManage` on the machine doing the export.

## Notes

The ISO build creates an installable Debian live system. The OVA export is a separate step because it packages an actual installed VirtualBox machine, including its virtual disk. Chromium is packaged as Potato Browser through its desktop launcher; it is not a separately maintained Chromium fork yet.

PotatoPtimizer only offers conservative cache/package cleanup and system information. It does not disable services, edit kernel settings, or delete personal files.
