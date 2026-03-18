# Linx Wi-Fi Tool

A small GTK desktop utility for `nmcli dev wifi show-password`.

## What it does

- Shows the current SSID, security type, and Wi-Fi password
- Renders a scannable Wi-Fi QR code
- Lets you refresh the values on demand
- Copies either the password alone or the full `nmcli` output
- Installs a normal launcher and a Cinnamon-friendly taskbar tray autostart entry

## Requirements

- `nmcli`
- `python3`
- `python3-gi`
- `python3-qrcode`
- `python3-pil` or Pillow
- GTK 3

## Install

```bash
./install.sh
```

This installs:

- `~/.local/bin/linx-wifi-tool`
- `~/.local/share/applications/com.linx.WifiPassword.desktop`
- `~/.local/share/icons/hicolor/scalable/apps/com.linx.WifiPassword.svg`
- `~/.config/autostart/com.linx.WifiPassword-tray.desktop`

The app menu entry opens the full window. The autostart entry launches a tray icon in Cinnamon so it stays available from the taskbar after login.

## Debian Installer

Build a `.deb` package:

```bash
./packaging/build-deb.sh
```

That creates `dist/linx-wifi-tool_1.0.0_all.deb`.

Install it with:

```bash
sudo apt install ./dist/linx-wifi-tool_1.0.0_all.deb
```

Uninstall it with:

```bash
sudo apt remove linx-wifi-tool
```

## Run without installing

```bash
python3 src/linx_wifi_tool.py --show
python3 src/linx_wifi_tool.py --tray
```

## Uninstall

```bash
./uninstall.sh
```
