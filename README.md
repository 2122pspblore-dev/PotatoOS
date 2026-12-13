# PotatoOS

PotatoOS is a customizable Debian 13 (Trixie) desktop for PCs and Oracle VirtualBox. It uses Xfce and includes a branded Chromium browser, a Linux app store, Windows compatibility tools, LibreOffice, and the original **potatoPtimzer** system monitor and game tuning panel.

## Desktop apps

- **Potato Browser** is Chromium with a PotatoOS start page, DuckDuckGo search, browser shortcuts, and managed privacy settings. The browser is Chromium-based with PotatoOS branding and configuration.
- **Doge AI Web App** opens the Doge AI Cloudflare Worker in its own Chromium app window: `https://doge-ai.2122pspblore.workers.dev/`.
- **Linux App Store** uses GNOME Software with Flatpak support. Flathub is configured as a system-wide software source. Install additional apps such as Bottles from the store.
- **Windows compatibility** includes Wine (64-bit and 32-bit), Winetricks, and Lutris. Many Windows desktop apps and some games work; compatibility varies by app. Bottles can be installed from the app store. Windows apps run with the signed-in user's file permissions, so only run software you trust.
- **Roblox limitation:** the standard Roblox Windows client is not currently supported through Wine because of Roblox's anti-cheat restrictions. PotatoOS does not promise Roblox compatibility.
- **Customize PotatoOS** opens Xfce Settings, where users can change themes, icons, fonts, panels, desktop behavior, and wallpapers. Additional themes and icons are included.
- **potatoPtimzer** shows CPU, memory, storage, process, temperature, and available GPU stats. It can request supported power profiles, launch compatible apps with GameMode, and clear only the signed-in user's cache. Hardware and power features depend on the hardware and drivers available.
- **LibreOffice** includes Writer, Calc, and Impress.
- **Xfce Task Manager** provides a separate process manager.

## UEFI installation and dual boot

The hybrid x86-64 installer ISO is built with Debian's live installer and UEFI GRUB support. Boot it from a UEFI USB drive and choose the graphical installer. For dual boot, use the installer's manual partitioning option and select the existing EFI System Partition without formatting it; create space for PotatoOS from Windows Disk Management first. Back up important files before changing partitions. Do not delete or format the Windows, EFI, or recovery partitions. The installer should install its boot entry alongside the existing OS, but firmware behavior varies by PC.

## Build the installer ISO

On Debian 13 or Ubuntu x86-64, install the live-build dependencies and run:

```bash
sudo apt update
sudo apt install -y live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin
git clone https://github.com/2122pspblore-dev/PotatoOS.git
cd PotatoOS
sudo ./scripts/build-iso.sh
```

The generated ISO is placed in `build/PotatoOS-amd64.iso`. The GitHub Actions workflow also builds this ISO and publishes it as a downloadable artifact when successful.

## Get the VirtualBox OVA

The **Build PotatoOS OVA** GitHub Actions workflow runs on pushes to `main` and can also be started manually. Open its completed run to download `potatoOS-ova` (the appliance) or `potatoOS-vbox` (a `.vbox` machine file with its matching VMDK disk). Artifacts are retained for 14 days.

The OVA builder starts from the official Debian 13 cloud image, verifies Debian's SHA-512 checksum, installs the same package list and desktop files used by the ISO, then creates a VirtualBox-compatible OVF package with a dynamically allocated VMDK. It uses KVM when available and falls back to QEMU TCG.

For a ready-to-open VirtualBox machine, download and extract the `potatoOS-vbox` artifact, then open `PotatoOS.vbox`. Keep the included VMDK disk in the same folder as the configuration.

Import `PotatoOS.ova` from VirtualBox using **File → Import Appliance**. It is configured for 2 CPUs, 4 GiB RAM, and a 32 GiB dynamic disk. The VM starts the `potatoos` Xfce session automatically.

To build locally on Debian or Ubuntu x86-64, install `qemu-system-x86`, `qemu-utils`, `cloud-image-utils`, `openssh-client`, `curl`, `python3`, and `tar`, then run:

```bash
bash scripts/build-ova.sh
```

The resulting appliance is written to `dist/PotatoOS.ova`.

## Project layout

- `config/package-lists/potatoos.list.chroot` defines the packages shared by ISO and OVA builds.
- `config/includes.chroot/` contains the browser, Doge AI launcher, start page, optimizer, and desktop defaults.
- `config/hooks/normal/` configures Flatpak and 32-bit Wine support for the live ISO.
- `scripts/build-iso.sh` builds the live installer ISO.
- `scripts/build-ova.sh` builds the VirtualBox appliance.
- `.github/workflows/` builds and publishes ISO and OVA artifacts.


## PotatoOS desktop refresh

The desktop now defaults to the Arc Dark theme, Papirus Dark icons, and a custom PotatoOS wallpaper. PotatoOS Hub has quick launch buttons for the browser, potatoPtimzer, Doge AI, Lutris, Wine setup, software store, desktop settings, sound mixer, btop, and Fastfetch. New live and installed users get desktop launchers for PotatoOS apps and LibreOffice.

The browser start page adds a clock, DuckDuckGo search, and shortcuts to privacy settings, history, downloads, extensions, browsing-data cleanup, a connection check, and Debian documentation.

The image includes btop and Fastfetch for system monitoring and hardware information, PipeWire audio with a volume mixer, and zram-tools configured for compressed swap on demand using up to 25% of RAM.
