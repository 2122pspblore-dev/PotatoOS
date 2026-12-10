#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${WORK_DIR:-$ROOT/.build}"
DIST="${DIST_DIR:-$ROOT/dist}"
BASE_URL="https://cloud.debian.org/images/cloud/trixie/latest"
IMAGE_NAME="debian-13-genericcloud-amd64.qcow2"
BASE_IMAGE="$WORK/$IMAGE_NAME"
DISK_IMAGE="$WORK/potatoos.qcow2"
SEED_IMAGE="$WORK/seed.iso"
SSH_KEY="$WORK/build_id_ed25519"
SERIAL_LOG="$WORK/guest-serial.log"
OVA="$DIST/PotatoOS.ova"
SSH_PORT=""
QEMU_PID=""

for required in curl qemu-img qemu-system-x86_64 cloud-localds ssh-keygen ssh python3 tar; do
  command -v "$required" >/dev/null 2>&1 || {
    echo "Missing required command: $required" >&2
    exit 2
  }
done

mkdir -p "$WORK" "$DIST"
rm -f "$OVA" "$SERIAL_LOG" "$SEED_IMAGE" "$DISK_IMAGE"

echo "Downloading the official Debian 13 cloud image..."
curl -fL --retry 5 --retry-all-errors --retry-delay 3 "$BASE_URL/$IMAGE_NAME" -o "$BASE_IMAGE"
curl -fL --retry 5 --retry-all-errors --retry-delay 3 "$BASE_URL/SHA512SUMS" -o "$WORK/SHA512SUMS"
(cd "$WORK" && grep -F " $IMAGE_NAME" SHA512SUMS | sha512sum --check --status) || {
  echo "The Debian cloud image checksum could not be verified." >&2
  exit 3
}

qemu-img convert -p -O qcow2 "$BASE_IMAGE" "$DISK_IMAGE"
qemu-img resize "$DISK_IMAGE" 32G
ssh-keygen -q -t ed25519 -N '' -f "$SSH_KEY"
PUBKEY="$(cat "$SSH_KEY.pub")"
PROVISION_B64="$(base64 -w 0 "$ROOT/scripts/provision-guest.sh")"
PACKAGE_LIST_B64="$(base64 -w 0 "$ROOT/config/package-lists/potatoos.list.chroot")"
ROOTFS="$WORK/rootfs"
rm -rf "$ROOTFS"
mkdir -p "$ROOTFS"

{
  cat <<EOF
#cloud-config
ssh_pwauth: false
disable_root: true
ssh_authorized_keys:
  - $PUBKEY
write_files:
  - path: /root/provision-potatoos.sh
    owner: root:root
    permissions: '0700'
    encoding: b64
    content: $PROVISION_B64
  - path: /root/potatoos-package-list
    owner: root:root
    permissions: '0600'
    encoding: b64
    content: $PACKAGE_LIST_B64
EOF
  while IFS= read -r -d '' file; do
    target_path="${file#"$ROOT/config/includes.chroot"}"
    encoded="$(base64 -w 0 "$file")"
    cat <<EOF
  - path: /root/rootfs$target_path
    owner: root:root
    permissions: '0644'
    encoding: b64
    content: $encoded
EOF
  done < <(find "$ROOT/config/includes.chroot" -type f -print0 | sort -z)
  cat <<'EOF'
runcmd:
  - [ bash, /root/provision-potatoos.sh ]
EOF
} > "$WORK/user-data.yaml"
cat > "$WORK/meta-data" <<'EOF'
instance-id: iid-potatoos-build
local-hostname: potatoos
EOF
cloud-localds "$SEED_IMAGE" "$WORK/user-data.yaml" "$WORK/meta-data"

SSH_PORT="$(python3 - <<'PY'
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    print(sock.getsockname()[1])
PY
)"

ACCEL=( -accel tcg,thread=multi -cpu max )
if [[ -r /dev/kvm ]]; then
  ACCEL=( -accel kvm -cpu host )
else
  echo "KVM is unavailable; building with QEMU TCG. This can take a while."
fi

qemu-system-x86_64 \
  "${ACCEL[@]}" \
  -m 4096 -smp 4 \
  -drive "file=$DISK_IMAGE,if=virtio,format=qcow2" \
  -drive "file=$SEED_IMAGE,if=virtio,format=raw,readonly=on" \
  -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:$SSH_PORT-:22" \
  -device virtio-net-pci,netdev=net0 \
  -display none -serial "file:$SERIAL_LOG" -monitor none -no-reboot \
  >"$WORK/qemu.log" 2>&1 &
QEMU_PID=$!
trap 'if [[ -n "${QEMU_PID:-}" ]] && kill -0 "$QEMU_PID" 2>/dev/null; then kill "$QEMU_PID" 2>/dev/null || true; fi; rm -f "$SSH_KEY" "$SSH_KEY.pub"' EXIT

SSH=(ssh -i "$SSH_KEY" -p "$SSH_PORT" -o BatchMode=yes -o ConnectTimeout=8 \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR debian@127.0.0.1)
deadline=$((SECONDS + 5400))
while (( SECONDS < deadline )); do
  if "${SSH[@]}" 'sudo test -f /var/lib/potatoos-build-complete' >/dev/null 2>&1; then
    echo "Guest provisioning finished; requesting cleanup and shutdown."
    "${SSH[@]}" 'sudo touch /var/lib/potatoos-build-shutdown' >/dev/null 2>&1 || true
    break
  fi
  if ! kill -0 "$QEMU_PID" 2>/dev/null; then
    echo "The temporary VM stopped before provisioning completed." >&2
    tail -n 120 "$SERIAL_LOG" 2>/dev/null || true
    cat "$WORK/qemu.log" 2>/dev/null || true
    exit 4
  fi
  sleep 10
done

if (( SECONDS >= deadline )); then
  echo "Timed out waiting for Debian provisioning. Guest console log follows:" >&2
  tail -n 120 "$SERIAL_LOG" 2>/dev/null || true
  exit 5
fi
wait "$QEMU_PID" || true
QEMU_PID=""

test -f "$DISK_IMAGE"
qemu-img check "$DISK_IMAGE"
CAPACITY="$(qemu-img info --output=json "$DISK_IMAGE" | python3 -c 'import json,sys; print(json.load(sys.stdin)["virtual-size"])')"
VMDK="$WORK/PotatoOS-disk1.vmdk"
qemu-img convert -p -f qcow2 -O vmdk -o subformat=streamOptimized "$DISK_IMAGE" "$VMDK"
python3 "$ROOT/scripts/write-ovf.py" --disk "$VMDK" --capacity-bytes "$CAPACITY" --output "$WORK/PotatoOS.ovf"
(cd "$WORK" && tar -cf "$OVA" PotatoOS.ovf PotatoOS-disk1.vmdk)

echo "PotatoOS appliance built: $OVA"
du -h "$OVA"

