#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.0.0}"
PYTHON_EXE="${PYTHON_EXE:-python3}"

RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
  x86_64|amd64) ARCH="amd64"; RPM_ARCH="x86_64"; ARCH_PKG="x86_64" ;;
  aarch64|arm64) ARCH="arm64"; RPM_ARCH="aarch64"; ARCH_PKG="aarch64" ;;
  *) echo "Unsupported architecture: $RAW_ARCH" >&2; exit 1 ;;
esac

OUT_DIR="dist"
APP_SLUG="projectile-motion-studio"
BIN_NAME="projectile-motion-studio"
PORTABLE_DIR="$OUT_DIR/ProjectileMotionStudio-linux-$ARCH-portable"
PORTABLE_TAR="$OUT_DIR/ProjectileMotionStudio-linux-$ARCH-portable.tar.gz"

mkdir -p "$OUT_DIR"

echo "Building Nuitka onefile binary for Linux ($ARCH)..."
"$PYTHON_EXE" -m nuitka \
  --onefile \
  --assume-yes-for-downloads \
  --enable-plugin=pyside6 \
  --include-qt-plugins=sensible,styles \
  --include-module=PySide6.QtOpenGL \
  --include-module=PySide6.QtOpenGLWidgets \
  --linux-icon=assets/icon.png \
  --include-data-dir=assets=assets \
  --nofollow-import-to=PyQt5,PyQt6,PySide2,tkinter,matplotlib,scipy,pandas \
  --output-dir="$OUT_DIR" \
  --output-filename="$BIN_NAME" \
  main.py

echo "Running packaged binary self-check..."
QT_QPA_PLATFORM=offscreen "$OUT_DIR/$BIN_NAME" --version
QT_QPA_PLATFORM=offscreen "$OUT_DIR/$BIN_NAME" --self-check

# Package portable archive
rm -rf "$PORTABLE_DIR"
mkdir -p "$PORTABLE_DIR"
cp "$OUT_DIR/$BIN_NAME" "$PORTABLE_DIR/$BIN_NAME"
cp assets/icon.png "$PORTABLE_DIR/icon.png"
cp installer/linux/projectile-motion-studio.desktop "$PORTABLE_DIR/"
tar -czf "$PORTABLE_TAR" -C "$OUT_DIR" "$(basename "$PORTABLE_DIR")"
echo "Portable tarball built: $PORTABLE_TAR"

# Stage filesystem tree for Linux installers (.deb / .rpm / .pkg.tar.zst)
STAGE_DIR="$OUT_DIR/stage-linux-$ARCH"
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR/usr/bin" \
         "$STAGE_DIR/usr/share/applications" \
         "$STAGE_DIR/usr/share/icons/hicolor/256x256/apps"
install -m 755 "$OUT_DIR/$BIN_NAME" "$STAGE_DIR/usr/bin/$BIN_NAME"
install -m 644 installer/linux/projectile-motion-studio.desktop "$STAGE_DIR/usr/share/applications/$APP_SLUG.desktop"
install -m 644 assets/icon.png "$STAGE_DIR/usr/share/icons/hicolor/256x256/apps/$APP_SLUG.png"

# Build .deb (Debian / Ubuntu / Mint / Pop!_OS)
if command -v dpkg-deb >/dev/null 2>&1; then
  DEB_STAGE="$OUT_DIR/deb-stage-$ARCH"
  rm -rf "$DEB_STAGE"
  cp -a "$STAGE_DIR" "$DEB_STAGE"
  mkdir -p "$DEB_STAGE/DEBIAN"
  cat > "$DEB_STAGE/DEBIAN/control" <<EOF
Package: $APP_SLUG
Version: $VERSION
Section: science
Priority: optional
Architecture: $ARCH
Maintainer: alim0820 <https://github.com/alim0820>
Description: Realistic 2D Projectile Motion Simulator
 Interactive 2D projectile motion simulator using RK4 numerical integration,
 ISA standard atmosphere, quadratic drag, Magnus spin, wind, and buoyancy.
EOF
  dpkg-deb --build --root-owner-group "$DEB_STAGE" "$OUT_DIR/ProjectileMotionStudio-linux-$ARCH.deb"
  echo "Debian package built: $OUT_DIR/ProjectileMotionStudio-linux-$ARCH.deb"
fi

# Build .rpm (Fedora / RHEL / openSUSE) and .pkg.tar.zst (Arch / Manjaro) via fpm if installed
if command -v fpm >/dev/null 2>&1; then
  fpm -s dir -t rpm -C "$STAGE_DIR" \
    --name "$APP_SLUG" \
    --version "$VERSION" \
    --architecture "$RPM_ARCH" \
    --description "Realistic 2D Projectile Motion Simulator" \
    --url "https://github.com/alim0820/projectile-motion-simulator" \
    --package "$OUT_DIR/ProjectileMotionStudio-linux-$ARCH.rpm" \
    --force \
    usr
  echo "RPM package built: $OUT_DIR/ProjectileMotionStudio-linux-$ARCH.rpm"

  fpm -s dir -t pacman -C "$STAGE_DIR" \
    --name "$APP_SLUG" \
    --version "$VERSION" \
    --architecture "$ARCH_PKG" \
    --description "Realistic 2D Projectile Motion Simulator" \
    --url "https://github.com/alim0820/projectile-motion-simulator" \
    --package "$OUT_DIR/ProjectileMotionStudio-linux-$ARCH.pkg.tar.zst" \
    --force \
    usr
  echo "Arch package built: $OUT_DIR/ProjectileMotionStudio-linux-$ARCH.pkg.tar.zst"
else
  echo "fpm not found; skipped .rpm and Arch .pkg.tar.zst creation."
fi
