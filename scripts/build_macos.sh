#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.1.0}"
PYTHON_EXE="${PYTHON_EXE:-python3}"

RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
  arm64) ARCH="arm64" ;;
  x86_64) ARCH="x64" ;;
  *) echo "Unsupported architecture: $RAW_ARCH" >&2; exit 1 ;;
esac

OUT_DIR="dist"
APP_NAME="ProjectileMotionStudio"
APP_BUNDLE="$OUT_DIR/$APP_NAME.app"
ICONSET_DIR="$OUT_DIR/icon.iconset"
ICNS_FILE="$OUT_DIR/icon.icns"

mkdir -p "$OUT_DIR"

# Generate .icns from assets/icon.png using macOS built-in sips & iconutil
rm -rf "$ICONSET_DIR" "$APP_BUNDLE" "$OUT_DIR/main.app"
mkdir -p "$ICONSET_DIR"
for size in 16 32 128 256 512; do
  sips -z "$size" "$size" assets/icon.png --out "$ICONSET_DIR/icon_${size}x${size}.png" >/dev/null
  double=$((size * 2))
  sips -z "$double" "$double" assets/icon.png --out "$ICONSET_DIR/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET_DIR" -o "$ICNS_FILE"

echo "Building Nuitka standalone .app bundle for macOS ($ARCH)..."
"$PYTHON_EXE" -m nuitka \
  --standalone \
  --assume-yes-for-downloads \
  --enable-plugin=pyside6 \
  --include-qt-plugins=sensible,styles \
  --include-module=PySide6.QtOpenGL \
  --include-module=PySide6.QtOpenGLWidgets \
  --macos-create-app-bundle \
  --macos-app-icon="$ICNS_FILE" \
  --macos-app-name="Projectile Motion Studio" \
  --macos-app-version="$VERSION" \
  --include-data-dir=assets=assets \
  --nofollow-import-to=PyQt5,PyQt6,PySide2,tkinter,matplotlib,scipy,pandas \
  --output-dir="$OUT_DIR" \
  --output-filename="$APP_NAME" \
  main.py

# Normalize app bundle directory name (Nuitka names the bundle after the entry script or product)
BUILT_APP="$(find "$OUT_DIR" -maxdepth 1 -type d -name "*.app" | head -n 1)"
if [[ -z "$BUILT_APP" ]]; then
  echo "ERROR: No .app bundle produced by Nuitka in $OUT_DIR" >&2
  ls -la "$OUT_DIR" >&2
  exit 1
fi
if [[ "$BUILT_APP" != "$APP_BUNDLE" ]]; then
  mv "$BUILT_APP" "$APP_BUNDLE"
fi

echo "Running packaged macOS app self-check..."
INNER_BIN="$APP_BUNDLE/Contents/MacOS/$APP_NAME"
if [[ ! -x "$INNER_BIN" ]]; then
  INNER_BIN="$(find "$APP_BUNDLE/Contents/MacOS" -type f -perm -0100 | head -n 1)"
fi
QT_QPA_PLATFORM=offscreen "$INNER_BIN" --version
QT_QPA_PLATFORM=offscreen "$INNER_BIN" --self-check

# Portable ZIP
PORTABLE_ZIP="$OUT_DIR/ProjectileMotionStudio-macos-$ARCH-portable.zip"
rm -f "$PORTABLE_ZIP"
ditto -c -k --sequesterRsrc --keepParent "$APP_BUNDLE" "$PORTABLE_ZIP"
echo "Portable macOS zip built: $PORTABLE_ZIP"

# Installer DMG
DMG_PATH="$OUT_DIR/ProjectileMotionStudio-macos-$ARCH.dmg"
DMG_STAGE="$OUT_DIR/dmg-stage-$ARCH"
rm -rf "$DMG_STAGE" "$DMG_PATH"
mkdir -p "$DMG_STAGE"
cp -R "$APP_BUNDLE" "$DMG_STAGE/"
ln -s /Applications "$DMG_STAGE/Applications"
hdiutil create -volname "Projectile Motion Studio" -srcfolder "$DMG_STAGE" -ov -format UDZO "$DMG_PATH"
echo "macOS DMG installer built: $DMG_PATH"
