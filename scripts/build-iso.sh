#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ $EUID -ne 0 ]]; then
  echo "Run with sudo: sudo ./scripts/build-iso.sh" >&2
  exit 1
fi

chmod +x auto/config \
  config/includes.chroot/usr/local/bin/potato-optimizer \
  config/includes.chroot/usr/local/bin/potato-browser \
  config/includes.chroot/usr/local/bin/doge-ai \
  config/hooks/normal/*.hook.chroot
mkdir -p build
lb clean --purge || true
lb config
lb build

shopt -s nullglob
images=(live-image-amd64.hybrid.iso *.hybrid.iso)
if (("${#images[@]}" == 0)); then
  echo "live-build finished but no hybrid ISO was found." >&2
  exit 1
fi
cp "${images[0]}" build/PotatoOS-amd64.iso
echo "Built: $ROOT/build/PotatoOS-amd64.iso"
