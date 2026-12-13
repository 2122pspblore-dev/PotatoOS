#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

# Enable Debian's official sections used by Wine, firmware, and VirtualBox tools.
for source_file in /etc/apt/sources.list.d/debian.sources; do
  if [[ -f "$source_file" ]]; then
    sed -i -E '/^Components:/ { /(^|[[:space:]])contrib([[:space:]]|$)/! s/main/main contrib non-free non-free-firmware/; }' "$source_file"
  fi
done

apt-get update
apt-get -y full-upgrade
dpkg --add-architecture i386
apt-get update

mapfile -t packages < <(sed -E 's/#.*//' /root/potatoos-package-list | awk 'NF { print $1 }')
apt-get install -y --no-install-recommends "${packages[@]}" wine32:i386

# Make Flathub available to all users in the installed system.
flatpak remote-add --system --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo

# Guest additions improve resizing and pointer integration when available.
if apt-cache show virtualbox-guest-x11 >/dev/null 2>&1; then
  apt-get install -y --no-install-recommends virtualbox-guest-utils virtualbox-guest-x11 || \
    echo 'VirtualBox guest tools could not be installed; using the virtual graphics adapter.'
fi

cp -a /root/rootfs/. /
chmod 0755 /usr/local/bin/potato-browser /usr/local/bin/potato-optimizer /usr/local/bin/doge-ai
systemctl enable lightdm NetworkManager power-profiles-daemon
systemctl set-default graphical.target

if ! getent group nopasswdlogin >/dev/null; then
  groupadd nopasswdlogin
fi
if ! id potatoos >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash potatoos
fi
usermod -aG audio,video,netdev,nopasswdlogin potatoos
install -d -o potatoos -g potatoos -m 0755 /home/potatoos/Desktop
cat > /home/potatoos/Desktop/set-password.desktop <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Set a password
Comment=Set a password before enabling remote access
Exec=xfce4-terminal --command=passwd
Icon=dialog-password
Terminal=false
Categories=System;
DESKTOP
chmod 0755 /home/potatoos/Desktop/set-password.desktop
chown potatoos:potatoos /home/potatoos/Desktop/set-password.desktop

cat > /etc/NetworkManager/NetworkManager.conf <<'NETWORK'
[main]
plugins=keyfile,ifupdown

[ifupdown]
managed=true
NETWORK

rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*.deb /tmp/* /var/tmp/*
touch /var/lib/potatoos-build-complete

# Keep the temporary key usable until the builder confirms provisioning.
for _ in $(seq 1 180); do
  [[ -e /var/lib/potatoos-build-shutdown ]] && break
  sleep 2
done
[[ -e /var/lib/potatoos-build-shutdown ]]

systemctl disable --now ssh.service 2>/dev/null || true
rm -f /home/debian/.ssh/authorized_keys /root/.ssh/authorized_keys
userdel -r debian 2>/dev/null || true
rm -f /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
touch /etc/cloud/cloud-init.disabled
truncate -s 0 /etc/machine-id
rm -f /var/lib/dbus/machine-id
ln -s /etc/machine-id /var/lib/dbus/machine-id
sync
systemctl poweroff
