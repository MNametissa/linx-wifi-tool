#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE_NAME="linx-wifi-tool"
PACKAGE_ID="com.linx.WifiPassword"
VERSION="${1:-1.0.0}"
ARCH="all"
OUTPUT_DIR="$ROOT_DIR/dist"
BUILD_ROOT="$OUTPUT_DIR/${PACKAGE_NAME}_${VERSION}_${ARCH}"
DEBIAN_DIR="$BUILD_ROOT/DEBIAN"

rm -rf "$BUILD_ROOT"

mkdir -p \
  "$DEBIAN_DIR" \
  "$BUILD_ROOT/usr/bin" \
  "$BUILD_ROOT/usr/share/applications" \
  "$BUILD_ROOT/usr/share/icons/hicolor/scalable/apps" \
  "$BUILD_ROOT/usr/share/doc/$PACKAGE_NAME" \
  "$BUILD_ROOT/etc/xdg/autostart"

install -m 0755 "$ROOT_DIR/src/linx_wifi_tool.py" "$BUILD_ROOT/usr/bin/linx-wifi-tool"
install -m 0644 "$ROOT_DIR/assets/com.linx.WifiPassword.svg" \
  "$BUILD_ROOT/usr/share/icons/hicolor/scalable/apps/${PACKAGE_ID}.svg"
install -m 0644 "$ROOT_DIR/README.md" "$BUILD_ROOT/usr/share/doc/$PACKAGE_NAME/README.md"

sed \
  -e "s|@APP_PATH@|linx-wifi-tool|g" \
  -e "s|@ICON_PATH@|${PACKAGE_ID}|g" \
  "$ROOT_DIR/share/${PACKAGE_ID}.desktop.in" \
  > "$BUILD_ROOT/usr/share/applications/${PACKAGE_ID}.desktop"

sed \
  -e "s|@APP_PATH@|linx-wifi-tool|g" \
  -e "s|@ICON_PATH@|${PACKAGE_ID}|g" \
  "$ROOT_DIR/share/${PACKAGE_ID}-tray.desktop.in" \
  > "$BUILD_ROOT/etc/xdg/autostart/${PACKAGE_ID}-tray.desktop"

cat > "$DEBIAN_DIR/control" <<EOF
Package: $PACKAGE_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: Codex Builder <codex@example.invalid>
Depends: python3, python3-gi, gir1.2-gtk-3.0, python3-qrcode, python3-pil, network-manager
Description: Taskbar Wi-Fi password viewer with QR code for Cinnamon
 A small GTK utility that shows the current Wi-Fi password, renders a
 scannable QR code, and installs a Cinnamon tray autostart entry.
EOF

cat > "$DEBIAN_DIR/postinst" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
EOF

cat > "$DEBIAN_DIR/postrm" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
EOF

chmod 0755 "$DEBIAN_DIR/postinst" "$DEBIAN_DIR/postrm"

dpkg-deb --build --root-owner-group "$BUILD_ROOT" "$OUTPUT_DIR/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"

printf 'Built package: %s\n' "$OUTPUT_DIR/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"
