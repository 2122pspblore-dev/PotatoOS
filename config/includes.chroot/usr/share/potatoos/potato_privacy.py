#!/usr/bin/env python3
"""A small privacy and security dashboard for PotatoOS."""
import subprocess

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk


TOOLS = [
    ("Browser privacy", "Site permissions, tracking protection, and safe browsing", "web-browser", ["/usr/local/bin/potato-browser", "chrome://settings/privacy"]),
    ("App permissions", "Control file, device, and network access for Flatpak apps", "application-x-executable", ["flatseal"]),
    ("Potato Firewall", "Manage inbound and outbound network rules", "security-high", ["gufw"]),
    ("Malware scan", "Choose files to scan with ClamAV", "security-high", ["clamtk"]),
    ("Security updates", "Review available package updates", "system-software-update", ["gnome-software"]),
]


class PrivacyDashboard(Gtk.Window):
    def __init__(self):
        super().__init__(title="PotatoOS Privacy Dashboard")
        self.set_default_size(620, 600)
        self.set_border_width(22)
        self.set_position(Gtk.WindowPosition.CENTER)

        screen = Gdk.Screen.get_default()
        if screen:
            style = Gtk.CssProvider()
            style.load_from_data(b"""
                window { background: #0c1120; color: #eef2fa; }
                label.heading { font-size: 24px; font-weight: 700; color: #f3f6fb; }
                label.muted { color: #aab5c8; }
                button.tile { background: #171f32; color: #eef2fa; border: 1px solid #2b3750; border-radius: 12px; padding: 12px; }
                button.tile:hover { background: #202d47; border-color: #c7ed54; }
            """)
            Gtk.StyleContext.add_provider_for_screen(screen, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(root)
        brand = Gtk.Label(label="POTATOOS · PRIVACY")
        brand.set_xalign(0)
        brand.get_style_context().add_class("muted")
        root.pack_start(brand, False, False, 0)
        title = Gtk.Label(label="Your security controls")
        title.set_xalign(0)
        title.get_style_context().add_class("heading")
        root.pack_start(title, False, False, 0)
        self.firewall = Gtk.Label(label="Firewall status: checking…")
        self.firewall.set_xalign(0)
        root.pack_start(self.firewall, False, False, 0)
        self.secure_boot = Gtk.Label(label="Secure Boot: checking…")
        self.secure_boot.set_xalign(0)
        root.pack_start(self.secure_boot, False, False, 0)

        for name, description, icon, command in TOOLS:
            button = Gtk.Button()
            button.get_style_context().add_class("tile")
            content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=13)
            content.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.DIALOG), False, False, 0)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            heading = Gtk.Label(label=name)
            heading.set_xalign(0)
            detail = Gtk.Label(label=description)
            detail.set_xalign(0)
            detail.set_line_wrap(True)
            detail.get_style_context().add_class("muted")
            labels.pack_start(heading, False, False, 0)
            labels.pack_start(detail, False, False, 0)
            content.pack_start(labels, True, True, 0)
            button.add(content)
            button.connect("clicked", self.launch, command)
            root.pack_start(button, False, False, 0)

        note = Gtk.Label(label="Debian security upgrades run automatically. Flatseal controls Flatpak app permissions.")
        note.set_xalign(0)
        note.set_line_wrap(True)
        note.get_style_context().add_class("muted")
        root.pack_start(note, False, False, 0)
        self.refresh_firewall()
        self.refresh_secure_boot()

    def refresh_firewall(self):
        try:
            result = subprocess.run(["ufw", "status"], capture_output=True, text=True, timeout=4)
            status = next((line.split(":", 1)[1].strip() for line in result.stdout.splitlines() if line.startswith("Status:")), "unavailable")
            self.firewall.set_text("Firewall status: " + status)
        except (OSError, subprocess.SubprocessError):
            self.firewall.set_text("Firewall status: unavailable")

    def refresh_secure_boot(self):
        try:
            result = subprocess.run(["mokutil", "--sb-state"], capture_output=True, text=True, timeout=4)
            status = result.stdout.strip() or result.stderr.strip()
            self.secure_boot.set_text("Secure Boot: " + (status or "not reported by firmware or VM"))
        except (OSError, subprocess.SubprocessError):
            self.secure_boot.set_text("Secure Boot: not reported by firmware or VM")

    def launch(self, _button, command):
        try:
            subprocess.Popen(command, start_new_session=True)
        except OSError as error:
            self.firewall.set_text("Could not open tool: " + str(error))


if __name__ == "__main__":
    window = PrivacyDashboard()
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    Gtk.main()
