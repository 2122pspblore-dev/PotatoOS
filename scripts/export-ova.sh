#!/usr/bin/env bash
set -euo pipefail
VM_NAME="${1:-PotatoOS}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/dist"
mkdir -p "$OUT"

if ! command -v VBoxManage >/dev/null 2>&1; then
  echo "VBoxManage was not found. Install Oracle VirtualBox first." >&2
  exit 1
fi
if ! VBoxManage showvminfo "$VM_NAME" >/dev/null 2>&1; then
  echo "VirtualBox VM '$VM_NAME' was not found." >&2
  echo "Create the VM, install PotatoOS, then run this script again." >&2
  exit 1
fi
STATE="$(VBoxManage showvminfo "$VM_NAME" --machinereadable | sed -n 's/^VMState="\(.*\)"/\1/p')"
if [[ "$STATE" != "poweroff" && "$STATE" != "saved" ]]; then
  echo "Shut down '$VM_NAME' completely before exporting (current state: $STATE)." >&2
  exit 1
fi
VBoxManage export "$VM_NAME" --output "$OUT/PotatoOS.ova" --ovf20
echo "OVA created: $OUT/PotatoOS.ova"
