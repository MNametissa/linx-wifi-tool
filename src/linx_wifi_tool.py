#!/usr/bin/env python3

from __future__ import annotations

import argparse
import io
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import gi
import qrcode
from PIL import Image

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")

from gi.repository import Gdk, GdkPixbuf, GLib, Gtk


APP_ID = "com.linx.WifiPassword"
APP_NAME = "Linx Wi-Fi Password"
NMCLI_COMMAND = ["nmcli", "dev", "wifi", "show-password"]
APP_DIR = Path(__file__).resolve().parent.parent


def resolve_icon_path() -> Path | None:
    env_path = os.environ.get("LINX_WIFI_TOOL_ICON_PATH")
    candidate_paths = [
        Path(env_path) if env_path else None,
        APP_DIR / "assets" / "com.linx.WifiPassword.svg",
        Path.home() / ".local/share/icons/hicolor/scalable/apps/com.linx.WifiPassword.svg",
        Path("/usr/share/icons/hicolor/scalable/apps/com.linx.WifiPassword.svg"),
    ]
    for candidate in candidate_paths:
        if candidate and candidate.exists():
            return candidate
    return None


ICON_PATH = resolve_icon_path()


@dataclass
class WifiDetails:
    ssid: str
    security: str
    password: str
    raw_output: str


def parse_nmcli_output(output: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for raw_line in output.splitlines():
        if ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        parsed[key.strip().lower()] = value.strip()
    return parsed


def run_nmcli() -> tuple[bool, WifiDetails | None, str]:
    try:
        completed = subprocess.run(
            NMCLI_COMMAND,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except FileNotFoundError:
        return False, None, "NetworkManager CLI (`nmcli`) is not installed."
    except subprocess.TimeoutExpired:
        return False, None, "Timed out while asking NetworkManager for the Wi-Fi password."
    except subprocess.CalledProcessError as exc:
        details = exc.stderr.strip() or exc.stdout.strip() or "Unknown error"
        return False, None, details

    stdout = completed.stdout.strip()
    parsed = parse_nmcli_output(stdout)
    details = WifiDetails(
        ssid=parsed.get("ssid", ""),
        security=parsed.get("security", ""),
        password=parsed.get("password", ""),
        raw_output=stdout,
    )
    return True, details, stdout


def escape_wifi_value(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    escaped = escaped.replace(";", r"\;")
    escaped = escaped.replace(",", r"\,")
    escaped = escaped.replace(":", r"\:")
    escaped = escaped.replace('"', r"\"")
    return escaped


def wifi_qr_payload(details: WifiDetails) -> str | None:
    if not details.ssid:
        return None

    security = details.security.upper()
    if "WEP" in security:
        qr_security = "WEP"
    elif "WPA" in security:
        qr_security = "WPA"
    else:
        qr_security = "nopass"

    return (
        f"WIFI:T:{qr_security};"
        f"S:{escape_wifi_value(details.ssid)};"
        f"P:{escape_wifi_value(details.password)};;"
    )


def build_qr_pixbuf(payload: str, size: int = 220) -> GdkPixbuf.Pixbuf:
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    image = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    image = image.resize((size, size), Image.Resampling.NEAREST)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    loader = GdkPixbuf.PixbufLoader.new_with_type("png")
    loader.write(buffer.getvalue())
    loader.close()
    pixbuf = loader.get_pixbuf()
    if pixbuf is None:
        raise RuntimeError("Failed to create QR pixbuf")
    return pixbuf


class WifiPasswordWindow(Gtk.Window):
    def __init__(self, controller: "WifiPasswordApp") -> None:
        super().__init__(title=APP_NAME)
        self.controller = controller
        self.set_default_size(480, 640)
        self.set_border_width(18)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(True)
        self.set_wmclass(APP_ID, APP_ID)
        if ICON_PATH is not None:
            self.set_icon_from_file(str(ICON_PATH))
        self.connect("delete-event", self.on_delete_event)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.add(outer)

        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.props.title = APP_NAME
        self.set_titlebar(header)

        refresh_button = Gtk.Button.new_with_label("Refresh")
        refresh_button.connect("clicked", self.on_refresh_clicked)
        header.pack_end(refresh_button)

        subtitle = Gtk.Label()
        subtitle.set_xalign(0)
        subtitle.set_line_wrap(True)
        subtitle.set_markup(
            "Click the tray icon or launch this app from the menu to reveal the current Wi-Fi password and QR code."
        )
        outer.pack_start(subtitle, False, False, 0)

        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        outer.pack_start(grid, False, False, 0)

        self.ssid_value = self.add_detail_row(grid, 0, "SSID")
        self.security_value = self.add_detail_row(grid, 1, "Security")

        password_label = Gtk.Label(label="Password")
        password_label.set_xalign(0)
        grid.attach(password_label, 0, 2, 1, 1)

        password_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        grid.attach(password_box, 1, 2, 1, 1)

        self.password_entry = Gtk.Entry()
        self.password_entry.set_visibility(False)
        self.password_entry.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "view-reveal-symbolic")
        self.password_entry.set_icon_activatable(Gtk.EntryIconPosition.SECONDARY, True)
        self.password_entry.connect("icon-release", self.on_toggle_password_visibility)
        self.password_entry.set_editable(False)
        password_box.pack_start(self.password_entry, True, True, 0)

        copy_password_button = Gtk.Button.new_with_label("Copy")
        copy_password_button.connect("clicked", self.on_copy_password_clicked)
        password_box.pack_start(copy_password_button, False, False, 0)

        qr_frame = Gtk.Frame(label="Wi-Fi QR Code")
        outer.pack_start(qr_frame, False, False, 0)

        qr_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        qr_frame.add(qr_box)

        self.qr_image = Gtk.Image()
        qr_box.pack_start(self.qr_image, False, False, 0)

        self.qr_hint = Gtk.Label(label="Scan this code to join the network.")
        self.qr_hint.set_xalign(0.5)
        qr_box.pack_start(self.qr_hint, False, False, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        outer.pack_start(actions, False, False, 0)

        copy_full_button = Gtk.Button.new_with_label("Copy Full Output")
        copy_full_button.connect("clicked", self.on_copy_full_clicked)
        actions.pack_start(copy_full_button, False, False, 0)

        hide_button = Gtk.Button.new_with_label("Hide to Taskbar")
        hide_button.connect("clicked", self.on_hide_clicked)
        actions.pack_start(hide_button, False, False, 0)

        expander = Gtk.Expander(label="Raw nmcli Output")
        outer.pack_start(expander, True, True, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        expander.add(scroller)

        self.raw_buffer = Gtk.TextBuffer()
        raw_view = Gtk.TextView(buffer=self.raw_buffer)
        raw_view.set_editable(False)
        raw_view.set_cursor_visible(False)
        raw_view.set_monospace(True)
        raw_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        scroller.add(raw_view)

        self.status_label = Gtk.Label()
        self.status_label.set_xalign(0)
        outer.pack_start(self.status_label, False, False, 0)

    def add_detail_row(self, grid: Gtk.Grid, row: int, title: str) -> Gtk.Label:
        title_label = Gtk.Label(label=title)
        title_label.set_xalign(0)
        value_label = Gtk.Label(label="Unavailable")
        value_label.set_xalign(0)
        value_label.set_selectable(True)
        grid.attach(title_label, 0, row, 1, 1)
        grid.attach(value_label, 1, row, 1, 1)
        return value_label

    def set_status(self, text: str) -> None:
        self.status_label.set_text(text)

    def refresh(self, announce: bool = False) -> None:
        ok, details, message = run_nmcli()
        self.controller.last_details = details

        if ok and details is not None:
            self.ssid_value.set_text(details.ssid or "Unavailable")
            self.security_value.set_text(details.security or "Unavailable")
            self.password_entry.set_text(details.password)
            self.raw_buffer.set_text(details.raw_output)
            self.update_qr(details)
            self.set_status("Ready")
            self.controller.update_tray_tooltip(details.ssid or APP_NAME)
            if announce:
                self.controller.notify("Wi-Fi details refreshed.")
            return

        self.ssid_value.set_text("Unavailable")
        self.security_value.set_text("Unavailable")
        self.password_entry.set_text("")
        self.raw_buffer.set_text(message or "No output available.")
        self.qr_image.clear()
        self.qr_hint.set_text("QR code unavailable.")
        self.set_status(message)
        self.controller.update_tray_tooltip(APP_NAME)
        if announce:
            self.controller.notify("Refresh failed.")

    def update_qr(self, details: WifiDetails) -> None:
        payload = wifi_qr_payload(details)
        if payload is None:
            self.qr_image.clear()
            self.qr_hint.set_text("QR code unavailable.")
            return
        try:
            pixbuf = build_qr_pixbuf(payload)
        except Exception:
            self.qr_image.clear()
            self.qr_hint.set_text("QR code could not be generated.")
            return
        self.qr_image.set_from_pixbuf(pixbuf)
        self.qr_hint.set_text("Scan this code to join the network.")

    def copy_text(self, text: str, success_message: str) -> None:
        if not text:
            self.controller.notify("Nothing to copy.")
            return
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text(text, -1)
        self.controller.notify(success_message)

    def show_now(self) -> None:
        self.show_all()
        self.present()

    def hide_now(self) -> None:
        self.hide()

    def on_refresh_clicked(self, _button: Gtk.Button) -> None:
        self.refresh(announce=True)

    def on_copy_password_clicked(self, _button: Gtk.Button) -> None:
        self.copy_text(self.password_entry.get_text(), "Password copied.")

    def on_copy_full_clicked(self, _button: Gtk.Button) -> None:
        start = self.raw_buffer.get_start_iter()
        end = self.raw_buffer.get_end_iter()
        text = self.raw_buffer.get_text(start, end, False)
        self.copy_text(text, "Full output copied.")

    def on_hide_clicked(self, _button: Gtk.Button) -> None:
        self.hide_now()

    def on_toggle_password_visibility(
        self,
        _entry: Gtk.Entry,
        _icon_pos: Gtk.EntryIconPosition,
        _event: Gdk.Event,
    ) -> None:
        visible = self.password_entry.get_visibility()
        self.password_entry.set_visibility(not visible)

    def on_delete_event(self, _window: Gtk.Window, _event: Gdk.Event) -> bool:
        self.hide_now()
        return True


class WifiPasswordApp:
    def __init__(self, start_hidden: bool) -> None:
        self.start_hidden = start_hidden
        self.last_details: WifiDetails | None = None
        self.window = WifiPasswordWindow(self)
        self.status_icon = self.create_status_icon()
        self.window.refresh(announce=False)

    def create_status_icon(self) -> Gtk.StatusIcon:
        status_icon = Gtk.StatusIcon()
        if ICON_PATH is not None:
            status_icon.set_from_file(str(ICON_PATH))
        else:
            status_icon.set_from_icon_name("network-wireless")
        status_icon.set_title(APP_NAME)
        status_icon.set_tooltip_text(APP_NAME)
        status_icon.set_visible(True)
        status_icon.connect("activate", self.on_status_icon_activate)
        status_icon.connect("popup-menu", self.on_status_icon_popup_menu)
        return status_icon

    def build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        show_item = Gtk.MenuItem(label="Show Wi-Fi Password")
        show_item.connect("activate", lambda *_args: self.show_window())
        menu.append(show_item)

        refresh_item = Gtk.MenuItem(label="Refresh")
        refresh_item.connect("activate", lambda *_args: self.window.refresh(announce=True))
        menu.append(refresh_item)

        copy_item = Gtk.MenuItem(label="Copy Password")
        copy_item.connect(
            "activate",
            lambda *_args: self.window.copy_text(self.window.password_entry.get_text(), "Password copied."),
        )
        menu.append(copy_item)

        menu.append(Gtk.SeparatorMenuItem())

        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", lambda *_args: self.quit())
        menu.append(quit_item)

        menu.show_all()
        return menu

    def update_tray_tooltip(self, text: str) -> None:
        self.status_icon.set_tooltip_text(text)

    def notify(self, message: str) -> None:
        self.status_icon.set_tooltip_text(message)
        if self.last_details and self.last_details.ssid:
            GLib.timeout_add_seconds(3, self.restore_default_tooltip)

    def restore_default_tooltip(self) -> bool:
        if self.last_details and self.last_details.ssid:
            self.update_tray_tooltip(self.last_details.ssid)
        else:
            self.update_tray_tooltip(APP_NAME)
        return False

    def show_window(self) -> None:
        self.window.show_now()

    def toggle_window(self) -> None:
        if self.window.get_visible():
            self.window.hide_now()
            return
        self.show_window()

    def on_status_icon_activate(self, _icon: Gtk.StatusIcon) -> None:
        self.toggle_window()

    def on_status_icon_popup_menu(
        self,
        _icon: Gtk.StatusIcon,
        button: int,
        activate_time: int,
    ) -> None:
        self.build_menu().popup(None, None, None, None, button, activate_time)

    def quit(self) -> None:
        Gtk.main_quit()

    def run(self) -> int:
        if not self.start_hidden:
            self.show_window()
        Gtk.main()
        return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=APP_NAME)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--tray", action="store_true", help="Start hidden and live in the taskbar tray.")
    group.add_argument("--show", action="store_true", help="Start with the main window visible.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    start_hidden = args.tray and not args.show
    app = WifiPasswordApp(start_hidden=start_hidden)
    return app.run()


if __name__ == "__main__":
    raise SystemExit(main())
