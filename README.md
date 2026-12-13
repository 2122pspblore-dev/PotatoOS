# PotatoOS

PotatoOS is a customizable Debian 13 (Trixie) desktop for PCs and Oracle VirtualBox. It uses Xfce and includes a branded Chromium browser, a Linux app store, Windows compatibility tools, LibreOffice, and the original **potatoPtimzer** system monitor and game tuning panel.

## Desktop apps

- **Potato Browser** is Chromium with a PotatoOS start page, DuckDuckGo search, browser shortcuts, and managed privacy settings. The browser is Chromium-based with PotatoOS branding and configuration.
- **Doge AI Web App** opens the Doge AI Cloudflare Worker in its own Chromium app window: `https://doge-ai.2122pspblore.workers.dev/`.
- **Linux App Store** uses GNOME Software with Flatpak support. Flathub is configured as a system-wide software source. Install additional apps such as Bottles from the store.
- **Windows compatibility** includes Wine (64-bit and 32-bit), Winetricks, and Lutris. Many Windows desktop apps and some games work; compatibility varies by app. Bottles can be installed from the app store. Windows apps run with the signed-in user's file permissions, so only run software you trust.
- **Roblox limitation:** the standard Roblox Windows client is not currently supported through Wine because of Roblox's anti-cheat restrictions. PotatoOS does not promise Roblox compatibility.
- **Customize PotatoOS** opens Xfce Settings, where users can change themes, icons, fonts, panels, desktop behavior, and wallpapers. Additional themes and icons are included.
- **potatoPtimzer** shows CPU, memory, storage, network speed, battery state, temperature, fans, and available GPU stats. It can switch automatically to power saver on battery, manage startup apps, launch games with GameMode, stop only processes owned by the signed-in user, inspect drive health, and clear only that user's cache. Hardware readings vary by PC and may not be exposed inside a VM.
- **LibreOffice** includes Writer, Calc, and Impress.
- **Xfce Task Manager** provides a separate process manager.

## PotatoOS v3 features

- **Performance:** automatic battery-aware power profiles, startup app settings, CPU/memory/storage/network monitors, zram, SMART drive-health tools, and GameMode. Fan, temperature, and GPU readings appear only when the hardware exposes them.
- **Security:** Potato Firewall (UFW/GUFW) starts with incoming traffic blocked and outgoing traffic allowed, while permitting KDE Connect on private local networks. AppArmor and unattended Debian security upgrades are enabled. Flatseal manages Flatpak permissions; ClamTk/ClamAV provides on-demand scans with database updates. The installer includes Debian's signed UEFI boot chain; firmware and revocation-list behavior can differ by PC.
- **Privacy and encryption:** Chromium privacy controls and Flatpak permissions are one click away. Cryptsetup and LVM tools support encrypted volumes; choose encryption in the installer or configure an encrypted drive with Disks.
- **Connectivity:** NetworkManager manages Wi-Fi, Ethernet, VPN, and DNS; OpenVPN and WireGuard tools are included. Blueman manages Bluetooth. KDE Connect can pair phones for nearby file sharing on the same network.
- **Development:** Git Cola and GitHub CLI, Python virtual environments, Node.js/npm, Geany, a terminal, virt-manager/QEMU, and rootless Podman with Compose are included.

Open **PotatoOS Hub** for the feature shortcuts. The same app launchers are copied to the desktop for new users.

## UEFI installation and dual boot

The hybrid x86-64 installer ISO uses Debian's signed UEFI Secure Boot loader and Debian's live installer. Boot it from a UEFI USB drive and choose the graphical installer. For dual boot, use manual partitioning and select the existing EFI System Partition without formatting it; create space for PotatoOS from Windows Disk Management first. Back up important files before changing partitions. Do not delete or format the Windows, EFI, or recovery partitions. Firmware behavior and Secure Boot revocation lists vary by PC.

## Build the installer ISO

On Debian 13 or Ubuntu x86-64, install the live-build dependencies and run:

```bash
sudo apt update
sudo apt install -y live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin shim-signed grub-efi-amd64-signed sbsigntool
git clone https://github.com/2122pspblore-dev/PotatoOS.git
cd PotatoOS
sudo ./scripts/build-iso.sh
```

The generated ISO is placed in `build/PotatoOS-amd64.iso`. GitHub Actions publishes **PotatoOS-amd64-ISO** after verifying both the UEFI boot entry and its signature. The workflow then builds and publishes the matching **PotatoOS-v3-VirtualBox** machine package. Artifacts are kept for 14 days.

## Get the VirtualBox machine

Open the completed **Build PotatoOS ISO** workflow run and download **PotatoOS-v3-VirtualBox**. Extract the package, keep `PotatoOS.vbox` and its matching VMDK in the same folder, then open `PotatoOS.vbox` in VirtualBox. If the machine build needs a retry, the separate **Rebuild PotatoOS VirtualBox machine** workflow can be run manually.

The machine builder starts from Debian 13's cloud image, verifies Debian's SHA-512 checksum, installs the same package list and desktop files used by the ISO, then imports the machine into VirtualBox to produce the `.vbox` configuration and disk. It uses KVM when available and falls back to QEMU TCG. The intermediate appliance file is not published.

The VM is configured for 2 CPUs, 4 GiB RAM, and a 32 GiB dynamic disk. The `potatoos` Xfce session starts automatically.

To build locally on Debian or Ubuntu x86-64, install `qemu-system-x86`, `qemu-utils`, `cloud-image-utils`, `openssh-client`, `curl`, `python3`, and `tar`, then run:

```bash
bash scripts/build-ova.sh
```

The resulting appliance is written to `dist/PotatoOS.ova`.

## Project layout

- `config/package-lists/potatoos.list.chroot` defines the packages shared by ISO and OVA builds.
- `config/includes.chroot/` contains the browser, Doge AI launcher, start page, optimizer, and desktop defaults.
- `config/hooks/normal/` configures Flatpak, Wine, desktop launchers, automatic security updates, and the first-boot firewall for the live ISO.
- `scripts/build-iso.sh` builds the live installer ISO.
- `scripts/build-ova.sh` builds the VirtualBox appliance.
- `.github/workflows/` builds and publishes the UEFI ISO first, then the matching VirtualBox machine.


## PotatoOS desktop refresh

The desktop now defaults to the Arc Dark theme, Papirus Dark icons, and a custom PotatoOS wallpaper. PotatoOS Hub has quick launch buttons for the browser, potatoPtimzer, Doge AI, Lutris, Wine setup, software store, desktop settings, sound mixer, btop, and Fastfetch. New live and installed users get desktop launchers for PotatoOS apps and LibreOffice.

The browser start page adds a clock, DuckDuckGo search, and shortcuts to privacy settings, history, downloads, extensions, browsing-data cleanup, a connection check, and Debian documentation.

The image includes btop and Fastfetch for system monitoring and hardware information, PipeWire audio with a volume mixer, and zram-tools configured for compressed swap on demand using up to 25% of RAM.
