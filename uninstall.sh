#!/usr/bin/env bash

set -euo pipefail

APP_ID="com.linx.WifiPassword"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
APPLICATIONS_DIR="$APP_DIR/applications"
ICON_DIR="$APP_DIR/icons/hicolor/scalable/apps"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

rm -f "$BIN_DIR/linx-wifi-tool"
rm -f "$APPLICATIONS_DIR/${APP_ID}.desktop"
rm -f "$ICON_DIR/${APP_ID}.svg"
rm -f "$AUTOSTART_DIR/${APP_ID}-tray.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPLICATIONS_DIR" >/dev/null 2>&1 || true
fi

printf 'Removed Linx Wi-Fi Password from your local applications and taskbar autostart.\n'
