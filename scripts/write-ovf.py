#!/usr/bin/env python3
"""Create a small OVF 1.0 descriptor for the PotatoOS VirtualBox disk."""

from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

OVF = "http://schemas.dmtf.org/ovf/envelope/1"
RASD = "http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_ResourceAllocationSettingData"
VSSD = "http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_VirtualSystemSettingData"
VBOX = "http://www.virtualbox.org/ovf/machine"
ET.register_namespace("ovf", OVF)
ET.register_namespace("rasd", RASD)
ET.register_namespace("vssd", VSSD)
ET.register_namespace("vbox", VBOX)


def qname(namespace: str, local: str) -> str:
    return f"{{{namespace}}}{local}"


def child(parent: ET.Element, namespace: str, local: str, text: str) -> ET.Element:
    element = ET.SubElement(parent, qname(namespace, local))
    element.text = text
    return element


def item(section: ET.Element, instance: str, kind: str, name: str, **extra: str) -> None:
    entry = ET.SubElement(section, qname(OVF, "Item"))
    child(entry, RASD, "AllocationUnits", "count" if kind in {"3", "6", "10", "17", "20"} else "byte")
    child(entry, RASD, "ElementName", name)
    child(entry, RASD, "InstanceID", instance)
    child(entry, RASD, "ResourceType", kind)
    for key, value in extra.items():
        child(entry, RASD, key, value)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--disk", required=True, type=Path)
    parser.add_argument("--capacity-bytes", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    envelope = ET.Element(qname(OVF, "Envelope"), {qname(OVF, "version"): "1.0"})
    refs = ET.SubElement(envelope, qname(OVF, "References"))
    ET.SubElement(refs, qname(OVF, "File"), {
        qname(OVF, "href"): args.disk.name,
        qname(OVF, "id"): "file1",
        qname(OVF, "size"): str(args.disk.stat().st_size),
    })
    disks = ET.SubElement(envelope, qname(OVF, "DiskSection"))
    child(disks, OVF, "Info", "Virtual disk information")
    ET.SubElement(disks, qname(OVF, "Disk"), {
        qname(OVF, "diskId"): "disk1",
        qname(OVF, "fileRef"): "file1",
        qname(OVF, "capacity"): str(args.capacity_bytes),
        qname(OVF, "capacityAllocationUnits"): "byte",
        qname(OVF, "format"): "http://www.vmware.com/interfaces/specifications/vmdk.html#streamOptimized",
    })
    systems = ET.SubElement(envelope, qname(OVF, "VirtualSystem"), {qname(OVF, "id"): "potatoOS"})
    child(systems, OVF, "Info", "PotatoOS Debian 13 virtual appliance")
    child(systems, OVF, "Name", "PotatoOS")
    os_section = ET.SubElement(systems, qname(OVF, "OperatingSystemSection"), {qname(OVF, "id"): "101"})
    child(os_section, OVF, "Info", "Debian GNU/Linux 64-bit")
    vbox_os = ET.SubElement(os_section, qname(VBOX, "OSType"), {qname(OVF, "required"): "false"})
    vbox_os.text = "Debian_64"
    hardware = ET.SubElement(systems, qname(OVF, "VirtualHardwareSection"))
    child(hardware, OVF, "Info", "Virtual hardware requirements")
    system = ET.SubElement(hardware, qname(VSSD, "System"))
    child(system, VSSD, "ElementName", "Virtual Hardware Family")
    child(system, VSSD, "InstanceID", "0")
    child(system, VSSD, "VirtualSystemIdentifier", "PotatoOS")
    child(system, VSSD, "VirtualSystemType", "virtualbox-2.2")

    item(hardware, "1", "3", "2 virtual CPUs", VirtualQuantity="2")
    item(hardware, "2", "4", "4096 MiB memory", VirtualQuantity="4294967296")
    item(hardware, "3", "20", "SATA Controller", Address="0", ResourceSubType="AHCI")
    item(hardware, "4", "17", "PotatoOS disk", HostResource="/disk/disk1", Parent="3", AddressOnParent="0")
    item(hardware, "5", "10", "Network adapter", AutomaticAllocation="true", Connection="NAT", ResourceSubType="82540EM")

    ET.indent(envelope, space="  ")
    args.output.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(envelope, encoding="utf-8"))
    ET.parse(args.output)


if __name__ == "__main__":
    main()


