#!/usr/bin/env python3
"""A small desktop launcher and system overview for PotatoOS."""
import subprocess
import gi
import psutil
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

APPS = [
    ("Potato Browser", "Custom Chromium start page", "web-browser", ["/usr/local/bin/potato-browser"]),
    ("potatoPtimzer", "System stats and safe tuning", "utilities-system-monitor", ["/usr/local/bin/potato-optimizer"]),
    ("Doge AI", "Open the AI web app", "applications-internet", ["/usr/local/bin/doge-ai"]),
    ("Game Library", "Browse games with Lutris", "applications-games", ["lutris"]),
    ("Windows Setup", "Configure Wine compatibility", "wine", ["winecfg"]),
    ("Software Store", "Find Debian and Flatpak apps", "org.gnome.Software", ["gnome-software"]),
    ("Desktop Settings", "Change themes and displays", "preferences-desktop-theme", ["xfce4-settings-manager"]),
    ("Sound Mixer", "Adjust output and app volume", "audio-volume-high", ["pavucontrol"]),
    ("Live Monitor", "Explore processes with btop", "utilities-system-monitor", ["xfce4-terminal", "--hold", "--execute", "btop"]),
    ("System Snapshot", "See hardware info with Fastfetch", "computer", ["xfce4-terminal", "--hold", "--execute", "fastfetch"]),
    ("Startup Apps", "Choose what starts when you sign in", "preferences-system-session", ["xfce4-session-settings"]),
    ("Potato Firewall", "Review your network firewall rules", "security-high", ["gufw"]),
    ("App Permissions", "Review Flatpak app access", "application-x-executable", ["flatseal"]),
    ("Malware Scan", "Scan selected files with ClamTk", "security-high", ["clamtk"]),
    ("Privacy Dashboard", "Browser, app permissions, firewall, and scans", "security-high", ["/usr/local/bin/potato-privacy"]),
    ("Disk Health & Encryption", "Inspect drives and set up encryption", "drive-harddisk", ["gnome-disks"]),
    ("Network & DNS", "Manage Wi-Fi, Ethernet, VPN, and DNS", "network-workgroup", ["nm-connection-editor"]),
    ("Bluetooth", "Pair and manage Bluetooth devices", "bluetooth", ["blueman-manager"]),
    ("Phone & File Share", "Pair a phone and send files nearby", "phone", ["kdeconnect-indicator"]),
    ("Git Client", "Browse repositories with Git Cola", "git", ["git-cola"]),
    ("GitHub Tools", "Use GitHub CLI from the terminal", "applications-development", ["xfce4-terminal", "--hold", "--execute", "gh"]),
    ("Code Editor", "Edit code with Geany", "applications-development", ["geany"]),
    ("Virtual Machines", "Create and manage virtual machines", "computer", ["virt-manager"]),
    ("Containers", "Inspect rootless Podman containers", "applications-system", ["xfce4-terminal", "--hold", "--execute", "podman", "ps", "--all"]),
    ("Developer Terminal", "Use Git, Python, Node.js, or Podman", "utilities-terminal", ["xfce4-terminal"]),
    ("Security Updates", "Open Software to review updates", "system-software-update", ["gnome-software"]),
]

class Hub(Gtk.Window):
    def __init__(self):
        super().__init__(title="PotatoOS Hub")
        self.set_default_size(980, 760)
        self.set_border_width(22)
        self.set_position(Gtk.WindowPosition.CENTER)
        screen = Gdk.Screen.get_default()
        if screen:
            css = Gtk.CssProvider()
            css.load_from_data(b"""
                window { background: #0c1120; color: #eef2fa; }
                label.heading { color: #f3f6fb; font-size: 27px; font-weight: 700; }
                label.muted { color: #aab5c8; }
                button.tile { background: #171f32; color: #eef2fa; border: 1px solid #2b3750; border-radius: 14px; padding: 14px; }
                button.tile:hover { background: #202d47; border-color: #c7ed54; }
                label.tile-title { color: #f3f6fb; font-size: 15px; font-weight: 700; }
            """)
            Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(root)
        brand = Gtk.Label()
        brand.set_markup('<span size="x-large" weight="bold" foreground="#c7ed54">POTATOOS</span>')
        brand.set_xalign(0)
        root.pack_start(brand, False, False, 0)
        heading = Gtk.Label(label="Your desktop, in one place")
        heading.get_style_context().add_class("heading")
        heading.set_xalign(0)
        root.pack_start(heading, False, False, 0)
        memory = psutil.virtual_memory().total / (1024 ** 3)
        threads = psutil.cpu_count(logical=True) or 1
        details = Gtk.Label(label="Debian 13 · Xfce · " + str(threads) + " CPU threads · " + format(memory, ".1f") + " GiB memory")
        details.get_style_context().add_class("muted")
        details.set_xalign(0)
        root.pack_start(details, False, False, 0)
        self.status = Gtk.Label(label="Choose a tool to get started.")
        self.status.get_style_context().add_class("muted")
        self.status.set_xalign(0)
        root.pack_start(self.status, False, False, 0)

        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.add(grid)
        root.pack_start(scroller, True, True, 0)
        for index, (name, description, icon, command) in enumerate(APPS):
            button = Gtk.Button()
            button.set_size_request(250, 104)
            button.set_tooltip_text(description)
            button.get_style_context().add_class("tile")
            content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=13)
            image = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.DIALOG)
            image.set_pixel_size(36)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            title = Gtk.Label(label=name)
            title.get_style_context().add_class("tile-title")
            title.set_xalign(0)
            detail = Gtk.Label(label=description)
            detail.get_style_context().add_class("muted")
            detail.set_xalign(0)
            detail.set_line_wrap(True)
            labels.pack_start(title, False, False, 0)
            labels.pack_start(detail, False, False, 0)
            content.pack_start(image, False, False, 0)
            content.pack_start(labels, True, True, 0)
            button.add(content)
            button.connect("clicked", self.launch, name, command)
            grid.attach(button, index % 2, index // 2, 1, 1)
        footer = Gtk.Label(label="Compressed ZRAM can help keep apps responsive when memory is busy.")
        footer.get_style_context().add_class("muted")
        footer.set_xalign(0)
        root.pack_start(footer, False, False, 3)

    def launch(self, _button, name, command):
        try:
            subprocess.Popen(command, start_new_session=True)
            self.status.set_text("Opening " + name + "…")
        except OSError as error:
            self.status.set_text("Could not open " + name + ": " + str(error))

if __name__ == "__main__":
    window = Hub()
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    Gtk.main()
