#!/usr/bin/env python3
"""A small GTK system monitor and safe tuning panel for PotatoOS."""

from __future__ import annotations

import shutil
import subprocess
import json
import os
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk
import psutil


def command_output(command: list[str]) -> str | None:
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=4)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def gpu_status() -> str:
    output = command_output([
        "nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
        "--format=csv,noheader,nounits",
    ])
    if output:
        return output.splitlines()[0]
    names = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel", "0x80ee": "VirtualBox"}
    readings = []
    for device in Path("/sys/class/drm").glob("card[0-9]*/device"):
        try:
            vendor_id = (device / "vendor").read_text().strip().lower()
        except OSError:
            continue
        name = names.get(vendor_id, "GPU")
        try:
            busy = (device / "gpu_busy_percent").read_text().strip()
        except OSError:
            busy = None
        try:
            used = int((device / "mem_info_vram_used").read_text().strip())
            total = int((device / "mem_info_vram_total").read_text().strip())
            memory = f" · VRAM {used / (1024 ** 2):.0f}/{total / (1024 ** 2):.0f} MiB"
        except (OSError, ValueError):
            memory = ""
        readings.append(f"{name}" + (f" · {busy}% busy" if busy is not None else "") + memory)
    if readings:
        return "; ".join(readings)
    return "No host GPU exposed by this VM"


def temperature_status() -> str:
    try:
        sensors = psutil.sensors_temperatures(fahrenheit=False)
    except (AttributeError, OSError):
        sensors = {}
    readings = [sensor.current for values in sensors.values() for sensor in values if sensor.current is not None]
    if readings:
        return f"{max(readings):.0f} °C peak"
    return "Unavailable in this VM"


def battery_status() -> tuple[str, bool | None]:
    try:
        battery = psutil.sensors_battery()
    except (AttributeError, OSError):
        battery = None
    if battery is None:
        return "Battery: Not reported by hardware", None
    state = "plugged in" if battery.power_plugged else "on battery"
    remaining = ""
    if battery.secsleft > 0 and not battery.power_plugged:
        hours, seconds = divmod(int(battery.secsleft), 3600)
        minutes = seconds // 60
        remaining = f" · about {hours}h {minutes}m left"
    return f"Battery: {battery.percent:.0f}% · {state}{remaining}", battery.power_plugged


def fan_status() -> str:
    try:
        sensors = psutil.sensors_fans()
    except (AttributeError, OSError):
        sensors = {}
    readings = [
        f"{name} {fan.current:.0f} RPM"
        for name, values in sensors.items()
        for fan in values
        if fan.current is not None
    ]
    return "; ".join(readings) if readings else "Unavailable on this hardware or VM"


def network_rates(previous: psutil._common.snetio | None, elapsed: float) -> tuple[str, psutil._common.snetio]:
    current = psutil.net_io_counters()
    if previous is None or elapsed <= 0:
        return "Network: Measuring…", current
    down = max(0, current.bytes_recv - previous.bytes_recv) / elapsed
    up = max(0, current.bytes_sent - previous.bytes_sent) / elapsed

    def speed(value: float) -> str:
        if value >= 1024 * 1024:
            return f"{value / (1024 * 1024):.1f} MiB/s"
        if value >= 1024:
            return f"{value / 1024:.0f} KiB/s"
        return f"{value:.0f} B/s"

    return f"Network: ↓ {speed(down)}  ↑ {speed(up)}", current


class PotatoOptimizer(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(title="potatoPtimzer")
        self.set_default_size(880, 620)
        self.set_border_width(18)
        self.set_position(Gtk.WindowPosition.CENTER)
        self._apply_style()
        self.settings_path = Path.home() / ".config/potatoos/optimizer.json"
        self.auto_power = self._load_auto_power()
        self.net_previous = psutil.net_io_counters()
        self.net_sample_time = time.monotonic()
        self.refresh_count = 0

        shell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(shell)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        title = Gtk.Label()
        title.set_markup('<span size="xx-large" weight="bold">potatoPtimzer</span>')
        title.set_xalign(0)
        subtitle = Gtk.Label(label="A clear view of your system")
        subtitle.get_style_context().add_class("muted")
        subtitle.set_xalign(0)
        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        heading.pack_start(title, False, False, 0)
        heading.pack_start(subtitle, False, False, 0)
        header.pack_start(heading, True, True, 0)
        shell.pack_start(header, False, False, 2)

        notebook = Gtk.Notebook()
        notebook.set_scrollable(True)
        shell.pack_start(notebook, True, True, 0)
        notebook.append_page(self._monitor_page(), Gtk.Label(label="Monitor"))
        notebook.append_page(self._tuning_page(), Gtk.Label(label="Tune"))
        notebook.append_page(self._cleanup_page(), Gtk.Label(label="Cleanup"))

        self.refresh_source = GLib.timeout_add_seconds(2, self.refresh)
        self.connect("destroy", self._on_destroy)
        self.refresh()

    @staticmethod
    def _apply_style() -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(b"""
            window { background: #111318; color: #f3f4f6; }
            notebook, notebook > header { background: #171a21; }
            notebook tab { padding: 9px 17px; }
            .card { background: #1b1f28; border-radius: 10px; padding: 14px; }
            .muted { color: #a9afbd; }
            progressbar trough { background: #303644; min-height: 9px; border-radius: 5px; }
            progressbar progress { background: #c7ed54; border-radius: 5px; }
            button { padding: 7px 11px; }
        """)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    @staticmethod
    def _card() -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.get_style_context().add_class("card")
        return card

    @staticmethod
    def _metric(label: str) -> tuple[Gtk.Label, Gtk.ProgressBar]:
        value = Gtk.Label(label="—")
        value.set_xalign(0)
        progress = Gtk.ProgressBar()
        progress.set_show_text(False)
        progress.set_fraction(0)
        return value, progress

    def _monitor_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=13)
        page.set_border_width(14)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        page.pack_start(row, False, False, 0)
        self.cpu_value, self.cpu_bar = self._metric("CPU")
        self.memory_value, self.memory_bar = self._metric("Memory")
        self.disk_value, self.disk_bar = self._metric("Disk")
        for name, value, bar in [
            ("Processor", self.cpu_value, self.cpu_bar),
            ("Memory", self.memory_value, self.memory_bar),
            ("Storage", self.disk_value, self.disk_bar),
        ]:
            card = self._card()
            label = Gtk.Label(label=name)
            label.set_xalign(0)
            card.pack_start(label, False, False, 0)
            card.pack_start(value, False, False, 0)
            card.pack_start(bar, False, False, 0)
            row.pack_start(card, True, True, 0)

        info = self._card()
        self.temperature_label = Gtk.Label(label="Temperature: checking…")
        self.gpu_label = Gtk.Label(label="GPU: checking…")
        self.battery_label = Gtk.Label(label="Battery: checking…")
        self.fan_label = Gtk.Label(label="Fan speed: checking…")
        self.network_label = Gtk.Label(label="Network: measuring…")
        self.disk_health_label = Gtk.Label(label="Drive health: open Disks for SMART status")
        self.temperature_label.set_xalign(0)
        self.gpu_label.set_xalign(0)
        self.battery_label.set_xalign(0)
        self.fan_label.set_xalign(0)
        self.network_label.set_xalign(0)
        self.disk_health_label.set_xalign(0)
        info.pack_start(self.temperature_label, False, False, 0)
        info.pack_start(self.gpu_label, False, False, 0)
        info.pack_start(self.battery_label, False, False, 0)
        info.pack_start(self.fan_label, False, False, 0)
        info.pack_start(self.network_label, False, False, 0)
        info.pack_start(self.disk_health_label, False, False, 0)
        disks_button = Gtk.Button(label="Open drive health and encryption tools")
        disks_button.set_halign(Gtk.Align.START)
        disks_button.connect("clicked", lambda *_args: self._launch_command(["gnome-disks"]))
        info.pack_start(disks_button, False, False, 0)
        page.pack_start(info, False, False, 0)

        process_card = self._card()
        title = Gtk.Label(label="Top processes")
        title.set_xalign(0)
        process_card.pack_start(title, False, False, 0)
        self.process_store = Gtk.ListStore(int, str, str, str, int)
        tree = Gtk.TreeView(model=self.process_store)
        self.process_tree = tree
        for title_text, column, expand in [
            ("PID", 0, False), ("Process", 1, True), ("CPU", 2, False), ("Memory", 3, False),
        ]:
            renderer = Gtk.CellRendererText()
            view_column = Gtk.TreeViewColumn(title_text, renderer, text=column)
            view_column.set_resizable(True)
            view_column.set_expand(expand)
            tree.append_column(view_column)
        scroller = Gtk.ScrolledWindow()
        scroller.set_min_content_height(240)
        scroller.add(tree)
        process_card.pack_start(scroller, True, True, 0)
        stop_button = Gtk.Button(label="Stop selected app")
        stop_button.set_halign(Gtk.Align.START)
        stop_button.connect("clicked", self._stop_selected_process)
        process_card.pack_start(stop_button, False, False, 0)
        process_note = Gtk.Label(label="Only apps owned by your signed-in user can be stopped here.")
        process_note.get_style_context().add_class("muted")
        process_note.set_xalign(0)
        process_card.pack_start(process_note, False, False, 0)
        page.pack_start(process_card, True, True, 0)
        return page

    def _tuning_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_border_width(14)
        card = self._card()
        title = Gtk.Label(label="Power profile")
        title.set_xalign(0)
        description = Gtk.Label(label="Request a profile supported by the system or VM host.")
        description.set_xalign(0)
        description.get_style_context().add_class("muted")
        self.profile_box = Gtk.ComboBoxText()
        for profile in ("balanced", "performance", "power-saver"):
            self.profile_box.append(profile, profile.replace("-", " ").title())
        self.profile_box.set_active_id("balanced")
        self.auto_power_button = Gtk.CheckButton(label="Automatically use power saver on battery")
        self.auto_power_button.set_active(self.auto_power)
        self.auto_power_button.connect("toggled", self._toggle_auto_power)
        apply_button = Gtk.Button(label="Apply profile")
        apply_button.connect("clicked", self._set_profile)
        self.profile_status = Gtk.Label(label="")
        self.profile_status.set_xalign(0)
        card.pack_start(title, False, False, 0)
        card.pack_start(description, False, False, 0)
        card.pack_start(self.profile_box, False, False, 0)
        card.pack_start(self.auto_power_button, False, False, 0)
        card.pack_start(apply_button, False, False, 0)
        card.pack_start(self.profile_status, False, False, 0)
        page.pack_start(card, False, False, 0)

        game_card = self._card()
        game_title = Gtk.Label(label="GameMode")
        game_title.set_xalign(0)
        game_description = Gtk.Label(
            label="Launch a compatible game or Windows app with GameMode active for that process."
        )
        game_description.set_line_wrap(True)
        game_description.set_xalign(0)
        game_description.get_style_context().add_class("muted")
        game_button = Gtk.Button(label="Choose an app to launch")
        game_button.set_halign(Gtk.Align.START)
        game_button.connect("clicked", self._launch_gamemode)
        game_card.pack_start(game_title, False, False, 0)
        game_card.pack_start(game_description, False, False, 0)
        game_card.pack_start(game_button, False, False, 0)
        page.pack_start(game_card, False, False, 0)

        notice = self._card()
        notice_label = Gtk.Label(
            label="Virtual machines limit access to host CPU and graphics controls. "
                  "This tool does not change clock speeds or overclock host hardware."
        )
        notice_label.set_line_wrap(True)
        notice_label.set_xalign(0)
        notice.pack_start(notice_label, False, False, 0)
        page.pack_start(notice, False, False, 0)
        return page

    def _load_auto_power(self) -> bool:
        try:
            settings = json.loads(self.settings_path.read_text())
            return bool(settings.get("automatic_battery_saver", True))
        except (OSError, ValueError, TypeError):
            return True

    def _toggle_auto_power(self, button: Gtk.CheckButton) -> None:
        self.auto_power = button.get_active()
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(json.dumps({"automatic_battery_saver": self.auto_power}, indent=2) + "\n")
        except OSError:
            pass

    @staticmethod
    def _launch_command(command: list[str]) -> None:
        try:
            subprocess.Popen(command, start_new_session=True)
        except OSError:
            return

    def _stop_selected_process(self, _button: Gtk.Button) -> None:
        selection = self.process_tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter is None:
            self.profile_status.set_text("Select one of your apps in the process list first.")
            return
        pid = model.get_value(tree_iter, 0)
        owner_uid = model.get_value(tree_iter, 4)
        if owner_uid != os.getuid() or pid == os.getpid():
            self.profile_status.set_text("For safety, system and other-user processes cannot be stopped here.")
            return
        name = model.get_value(tree_iter, 1)
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.CANCEL,
            text=f"Stop {name}?",
        )
        dialog.format_secondary_text("The app may lose unsaved work. PotatoOS will not stop system processes.")
        dialog.add_button("Stop app", Gtk.ResponseType.ACCEPT)
        response = dialog.run()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        try:
            process = psutil.Process(pid)
            if process.uids().real != os.getuid():
                self.profile_status.set_text("That process is no longer owned by your user.")
                return
            process.terminate()
            self.profile_status.set_text(f"Asked {name} to close.")
            selection.unselect_all()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            self.profile_status.set_text("The app has already closed or could not be stopped.")

    def _launch_gamemode(self, _button: Gtk.Button) -> None:
        dialog = Gtk.FileChooserNative.new(
            "Choose an app to launch", self, Gtk.FileChooserAction.OPEN, "Launch", "Cancel"
        )
        windows_filter = Gtk.FileFilter()
        windows_filter.set_name("Windows programs (*.exe)")
        windows_filter.add_pattern("*.exe")
        windows_filter.add_pattern("*.EXE")
        dialog.add_filter(windows_filter)
        all_filter = Gtk.FileFilter()
        all_filter.set_name("All files")
        all_filter.add_pattern("*")
        dialog.add_filter(all_filter)
        response = dialog.run()
        target = dialog.get_filename() if response == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        if not target:
            return
        if target.lower().endswith(".exe"):
            command = ["/usr/games/gamemoderun", "wine", target]
        else:
            command = ["/usr/games/gamemoderun", target]
        try:
            subprocess.Popen(command, start_new_session=True)
            self.profile_status.set_text(f"Launched {Path(target).name} with GameMode.")
        except OSError as error:
            self.profile_status.set_text(f"Could not launch app: {error}")

    def _cleanup_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_border_width(14)
        card = self._card()
        title = Gtk.Label(label="Clear this user's cache")
        title.set_xalign(0)
        detail = Gtk.Label(label="Removes temporary files in ~/.cache. Documents and browser profiles are kept.")
        detail.set_line_wrap(True)
        detail.set_xalign(0)
        detail.get_style_context().add_class("muted")
        button = Gtk.Button(label="Clear user cache")
        button.set_halign(Gtk.Align.START)
        button.connect("clicked", self._clear_cache)
        self.cleanup_status = Gtk.Label(label="")
        self.cleanup_status.set_xalign(0)
        card.pack_start(title, False, False, 0)
        card.pack_start(detail, False, False, 0)
        card.pack_start(button, False, False, 0)
        card.pack_start(self.cleanup_status, False, False, 0)
        page.pack_start(card, False, False, 0)
        return page

    def _set_profile(self, _button: Gtk.Button) -> None:
        if self.auto_power_button.get_active():
            self.auto_power_button.set_active(False)
        profile = self.profile_box.get_active_id()
        if not profile:
            return
        try:
            subprocess.run(["powerprofilesctl", "set", profile], check=True, capture_output=True, text=True, timeout=8)
            self.profile_status.set_text(f"Requested: {profile.replace('-', ' ')}")
        except (OSError, subprocess.SubprocessError) as error:
            detail = getattr(error, "stderr", "") or str(error)
            self.profile_status.set_text(f"Profile unavailable here: {detail.strip()[:140]}")

    def _clear_cache(self, _button: Gtk.Button) -> None:
        cache = Path.home() / ".cache"
        if cache.is_symlink() or not cache.is_dir():
            self.cleanup_status.set_text("No local cache folder was found.")
            return
        removed = 0
        for entry in cache.iterdir():
            try:
                if entry.is_symlink() or entry.is_file():
                    entry.unlink()
                elif entry.is_dir():
                    shutil.rmtree(entry)
                removed += 1
            except OSError:
                continue
        self.cleanup_status.set_text(f"Cleared {removed} cache items for {Path.home().name}.")

    def refresh(self) -> bool:
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        self.cpu_value.set_text(f"{cpu:.0f}% · {psutil.cpu_count(logical=True) or 1} threads")
        self.cpu_bar.set_fraction(min(cpu / 100, 1))
        self.memory_value.set_text(f"{memory.percent:.0f}% · {memory.used / (1024 ** 3):.1f} / {memory.total / (1024 ** 3):.1f} GiB")
        self.memory_bar.set_fraction(memory.percent / 100)
        self.disk_value.set_text(f"{disk.percent:.0f}% · {disk.used / (1024 ** 3):.1f} / {disk.total / (1024 ** 3):.1f} GiB")
        self.disk_bar.set_fraction(disk.percent / 100)
        self.temperature_label.set_text(f"Temperature: {temperature_status()}")
        self.gpu_label.set_text(f"GPU: {gpu_status()}")
        battery_text, plugged_in = battery_status()
        self.battery_label.set_text(battery_text)
        self.fan_label.set_text(f"Fan speed: {fan_status()}")
        now = time.monotonic()
        network_text, self.net_previous = network_rates(self.net_previous, now - self.net_sample_time)
        self.network_label.set_text(network_text)
        self.net_sample_time = now
        self.disk_health_label.set_text(
            "Drive health: SMART tools are ready; open Disks (USB and VM drives may hide health data)"
            if shutil.which("smartctl") else "Drive health: open Disks to inspect available drive health data"
        )
        self.refresh_count += 1
        if self.auto_power and plugged_in is not None and self.refresh_count % 30 == 0:
            target_profile = "balanced" if plugged_in else "power-saver"
            current_profile = command_output(["powerprofilesctl", "get"])
            if current_profile != target_profile:
                try:
                    subprocess.run(
                        ["powerprofilesctl", "set", target_profile],
                        check=True, capture_output=True, text=True, timeout=8,
                    )
                    self.profile_status.set_text(f"Automatic profile: {target_profile.replace('-', ' ')}")
                except (OSError, subprocess.SubprocessError):
                    pass

        rows = []
        for process in psutil.process_iter(["pid", "name", "memory_percent", "uids"]):
            try:
                uids = process.info["uids"]
                rows.append((
                    process.info["pid"], process.info["name"] or "unknown",
                    process.cpu_percent(interval=None), process.info["memory_percent"] or 0.0,
                    uids.real if uids else -1,
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        rows.sort(key=lambda row: row[2], reverse=True)
        _model, selected = self.process_tree.get_selection().get_selected()
        if selected is None:
            self.process_store.clear()
            for pid, name, cpu_percent, memory_percent, owner_uid in rows[:12]:
                self.process_store.append((pid, name[:52], f"{cpu_percent:.1f}%", f"{memory_percent:.1f}%", owner_uid))
        return True

    def _on_destroy(self, *_args: object) -> None:
        if self.refresh_source:
            GLib.source_remove(self.refresh_source)
            self.refresh_source = 0
        Gtk.main_quit()


if __name__ == "__main__":
    app = PotatoOptimizer()
    app.show_all()
    Gtk.main()


