#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="com.linx.WifiPassword"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
APPLICATIONS_DIR="$APP_DIR/applications"
ICON_DIR="$APP_DIR/icons/hicolor/scalable/apps"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

mkdir -p "$BIN_DIR" "$APPLICATIONS_DIR" "$ICON_DIR" "$AUTOSTART_DIR"

install -m 0755 "$ROOT_DIR/src/linx_wifi_tool.py" "$BIN_DIR/linx-wifi-tool"
install -m 0644 "$ROOT_DIR/assets/com.linx.WifiPassword.svg" "$ICON_DIR/${APP_ID}.svg"

sed \
  -e "s|@APP_PATH@|$BIN_DIR/linx-wifi-tool|g" \
  -e "s|@ICON_PATH@|$ICON_DIR/${APP_ID}.svg|g" \
  "$ROOT_DIR/share/${APP_ID}.desktop.in" \
  > "$APPLICATIONS_DIR/${APP_ID}.desktop"

sed \
  -e "s|@APP_PATH@|$BIN_DIR/linx-wifi-tool|g" \
  -e "s|@ICON_PATH@|$ICON_DIR/${APP_ID}.svg|g" \
  "$ROOT_DIR/share/${APP_ID}-tray.desktop.in" \
  > "$AUTOSTART_DIR/${APP_ID}-tray.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPLICATIONS_DIR" >/dev/null 2>&1 || true
fi

printf 'Installed launcher: %s\n' "$APPLICATIONS_DIR/${APP_ID}.desktop"
printf 'Installed command: %s\n' "$BIN_DIR/linx-wifi-tool"
printf 'Installed autostart tray entry: %s\n' "$AUTOSTART_DIR/${APP_ID}-tray.desktop"

if [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]; then
  nohup "$BIN_DIR/linx-wifi-tool" --tray >/dev/null 2>&1 &
  tray_pid=$!
  sleep 1
  if kill -0 "$tray_pid" >/dev/null 2>&1; then
    printf 'Tray icon started for the current desktop session.\n'
  else
    printf 'Tray autostart is installed, but the tray icon could not be started from this shell session.\n'
    printf 'Open the launcher once from your desktop session, or log out and back in.\n'
  fi
else
  printf 'Log out and back in, or run `%s --tray`, to place it in the taskbar tray now.\n' "$BIN_DIR/linx-wifi-tool"
fi
