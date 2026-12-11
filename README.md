# PotatoOS

PotatoOS is a lightweight Debian 13 (Trixie) desktop for Oracle VirtualBox. It uses Xfce and includes Chromium, LibreOffice, Wine for Windows app compatibility, and an original system monitor and game tuning panel called **potatoPtimzer**.

## Desktop apps

- **Potato Browser** is Chromium with a PotatoOS start page, DuckDuckGo search, browser shortcuts, bookmarks, and managed privacy settings. The Chromium engine is the Debian package, with PotatoOS branding and configuration around it.
- **potatoPtimzer** shows CPU, memory, storage, process, temperature, and available GPU stats. It can request supported power profiles, launch compatible apps with GameMode, and clear only the signed-in user's cache. Hardware and power features depend on what the VirtualBox guest can access; it does not overclock the host GPU.
- **Wine** supports many Windows apps, with both 64-bit and 32-bit runtime packages. Open an `.exe` with Wine or run `wine program.exe` in a terminal. App compatibility varies. Wine apps run with the signed-in user's file permissions, so run only installers you trust.
- **LibreOffice** includes Writer, Calc, and Impress.
- **Xfce Task Manager** provides a separate process manager.

## Get the VirtualBox OVA

The **Build PotatoOS OVA** GitHub Actions workflow runs on pushes to `main` and can also be started manually. Open its completed run to download `potatoOS-ova` (the appliance) or `potatoOS-vbox` (a `.vbox` machine file with its matching VMDK disk). Artifacts are retained for 14 days.

The OVA builder starts from the official Debian 13 cloud image, verifies Debian's SHA-512 checksum, installs the same package list and desktop files used by the ISO, then creates a VirtualBox-compatible OVF package with a dynamically allocated VMDK. It uses KVM when available and falls back to QEMU TCG.

For a ready-to-open VirtualBox machine, download and extract the `potatoOS-vbox` artifact, then open `PotatoOS.vbox`. Keep the included VMDK disk in the same folder as the configuration.

Import `PotatoOS.ova` from VirtualBox using **File → Import Appliance**. It is configured for 2 CPUs, 4 GiB RAM, and a 32 GiB dynamic disk. The VM starts the `potatoos` Xfce session automatically. Set a password with `passwd` before enabling remote login or using the VM on a shared computer; SSH is disabled in the appliance.

To build locally on Debian or Ubuntu x86_64, install `qemu-system-x86`, `qemu-utils`, `cloud-image-utils`, `openssh-client`, `curl`, `python3`, and `tar`, then run:

```bash
bash scripts/build-ova.sh
```

The resulting appliance is written to `dist/PotatoOS.ova`.

## Build the installer ISO

On Debian 13 or Ubuntu, install the live-build dependencies and run:

```bash
sudo apt update
sudo apt install -y live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin
git clone https://github.com/2122pspblore-dev/PotatoOS.git
cd PotatoOS
sudo ./scripts/build-iso.sh
```

The generated ISO is placed in `build/PotatoOS-amd64.iso` and can be booted or installed in VirtualBox.

## Export a manually installed VM

For a VM created and installed by hand, shut it down and run:

```bash
./scripts/export-ova.sh "PotatoOS"
```

This exports the named VirtualBox VM to `dist/PotatoOS.ova` using `VBoxManage`.

## Project layout

- `config/package-lists/potatoos.list.chroot` is shared by the live ISO and OVA build.
- `config/includes.chroot/` contains the browser, start page, Chromium policy, optimizer, and desktop defaults.
- `config/hooks/normal/` enables 32-bit Wine support for the live ISO.
- `scripts/build-iso.sh` builds the installer/live ISO.
- `scripts/build-ova.sh` builds the complete VirtualBox appliance.
- `.github/workflows/` builds and publishes ISO and OVA artifacts.

