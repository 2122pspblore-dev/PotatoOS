#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ $EUID -ne 0 ]]; then
  echo "Run with sudo: sudo ./scripts/build-iso.sh" >&2
  exit 1
fi
chmod +x auto/config \
  config/includes.chroot/usr/local/bin/potato-optimizer \
  config/includes.chroot/usr/local/bin/potato-browser \
  config/includes.chroot/usr/local/bin/doge-ai \
  config/includes.chroot/usr/local/bin/potato-hub \
  config/includes.chroot/usr/local/bin/potato-privacy \
  config/includes.chroot/usr/local/bin/potatoos-desktop-branding \
  config/includes.chroot/usr/local/bin/potato-update-center \
  config/includes.chroot/usr/local/sbin/potatoos-update \
  config/hooks/normal/*.hook.chroot
mkdir -p build
lb clean --purge || true
lb config
lb build
for image in live-image-amd64.hybrid.iso *.hybrid.iso; do
  if [ -f "$image" ]; then
    cp "$image" build/PotatoOS-amd64.iso
    echo "Built: $ROOT/build/PotatoOS-amd64.iso"
    exit 0
  fi
done
echo "live-build finished but no hybrid ISO was found." >&2
exit 1
