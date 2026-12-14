# PotatoOS

PotatoOS is a customizable desktop operating system for 64-bit PCs and Oracle VirtualBox. It includes a branded desktop, custom Chromium browser, app store, Windows compatibility tools, LibreOffice, PotatoPtimzer performance tools, and a dedicated Update Center.

## PotatoOS 4 highlights

- **Update Center:** checks the official GitHub release channel, downloads a release bundle, verifies its SHA-256 checksum, backs up replaced files, and installs updates without reflashing a USB drive.
- **Fresh visual identity:** PotatoOS system identity, dark desktop styling, custom wallpaper, refreshed browser start page, and redesigned Control Center.
- **No phone-link app:** phone pairing and nearby phone-sharing launchers and packages are not included.
- **Performance:** battery-aware power profiles, startup app controls, CPU/memory/storage/network monitors, zram, SMART drive-health tools, and GameMode.
- **Security and privacy:** firewall, AppArmor, automatic security updates, Flatpak permissions, and on-demand malware scans.
- **Productivity:** LibreOffice, browser, notes, code editor, Git tools, virtual machines, and containers.
- **Windows compatibility:** Wine, Winetricks, and Lutris. Compatibility varies by application. The standard Roblox Windows client is not supported through Wine because of its anti-cheat restrictions.

## Remote updates

Open **PotatoOS Update Center** from the desktop or PotatoOS Hub. It checks the latest stable release automatically when opened and compares it with the installed build. Updates are downloaded from the official release channel, checked against SHA-256 sums, and installed only after administrator approval. Existing files are backed up under `/var/backups/potatoos/`; updater logs are written to `/var/log/potatoos-updater.log`.

Updates do not require reinstalling from a USB drive. Save your work before installing and restart when the update finishes. The updater refreshes system packages after applying the verified PotatoOS overlay.

## Build the installer image

Run the build workflow from GitHub Actions, or build locally on a compatible Linux build host:

```bash
git clone https://github.com/2122pspblore-dev/PotatoOS.git
cd PotatoOS
sudo ./scripts/build-iso.sh
```

The generated image is placed in `build/PotatoOS-amd64.iso`. The CI workflow retries failed dependency installation and image builds up to five times, verifies the UEFI boot entry and signature, then builds the matching VirtualBox machine.

## VirtualBox

Download the **PotatoOS-v4-VirtualBox** artifact from a successful workflow run. Extract the package and open `PotatoOS.vbox` in VirtualBox. The VM uses 2 CPUs, 4 GiB RAM, and a dynamically allocated disk.

## Project layout

- `config/package-lists/` defines installed applications.
- `config/includes.chroot/` contains PotatoOS apps, desktop launchers, browser assets, and system defaults.
- `config/hooks/normal/` configures the desktop identity, security defaults, and first-boot setup.
- `scripts/build-iso.sh` builds the installer image.
- `scripts/build-ova.sh` builds the VirtualBox appliance.
- `.github/workflows/` builds, verifies, and publishes OS artifacts.
