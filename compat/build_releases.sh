#!/usr/bin/env bash
set -e

COMPAT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$(cd "$COMPAT_DIR/.." && pwd)"
VER="${1:-1.0.0}"
DIST_DIR="$SRC_DIR/dist"
BUILD_TMP="$(mktemp -d)"

rm -rf "$DIST_DIR"
mkdir -p "$DIST_DIR"

echo "1/5 Сборка .run установщика в 1 клик..."
RUN_FILE="$DIST_DIR/DolbyDTSCinema3D-${VER}-linux.run"
cat > "$RUN_FILE" << 'STUB'
#!/usr/bin/env bash
set -e
TMP_EXT="$(mktemp -d)"
trap 'rm -rf "$TMP_EXT"' EXIT
SKIP=$(awk '/^__ARCHIVE_BELOW__/ {print NR + 1; exit 0;}' "$0")
tail -n +"$SKIP" "$0" | tar -xz -C "$TMP_EXT"
chmod +x "$TMP_EXT/compat/install_universal.sh"
exec "$TMP_EXT/compat/install_universal.sh"
__ARCHIVE_BELOW__
STUB
tar -czf - -C "$SRC_DIR" main.py audio_engine.py ui_3d.py themes_3d.py icon.png hrir compat >> "$RUN_FILE"
chmod +x "$RUN_FILE"

echo "2/5 Сборка gui-installer.tar.gz..."
GUI_STAGE="$BUILD_TMP/dolby-dts-cinema-3d-v${VER}-gui-installer"
mkdir -p "$GUI_STAGE"
cp -r "$SRC_DIR/main.py" "$SRC_DIR/audio_engine.py" "$SRC_DIR/ui_3d.py" "$SRC_DIR/themes_3d.py" "$SRC_DIR/icon.png" "$SRC_DIR/hrir" "$SRC_DIR/compat" "$SRC_DIR/install.sh" "$SRC_DIR/requirements.txt" "$GUI_STAGE/"
cat > "$GUI_STAGE/INSTALL.desktop" << 'GDESK'
[Desktop Entry]
Type=Application
Name=Install Dolby & DTS Cinema 3D Pro
Exec=bash -c 'cd "$(dirname "%k")" && ./compat/install_universal.sh'
Icon=system-software-install
Terminal=true
GDESK
chmod +x "$GUI_STAGE/INSTALL.desktop" "$GUI_STAGE/install.sh" "$GUI_STAGE/compat/install_universal.sh"
tar -czf "$DIST_DIR/dolby-dts-cinema-3d-v${VER}-gui-installer.tar.gz" -C "$BUILD_TMP" "dolby-dts-cinema-3d-v${VER}-gui-installer"

echo "3/5 Сборка .deb пакета..."
DEB_ROOT="$BUILD_TMP/deb"
mkdir -p "$DEB_ROOT/DEBIAN" \
         "$DEB_ROOT/usr/share/dolby-dts-cinema-3d" \
         "$DEB_ROOT/usr/bin" \
         "$DEB_ROOT/usr/share/applications" \
         "$DEB_ROOT/usr/share/icons/hicolor/256x256/apps"

cp -r "$SRC_DIR/main.py" "$SRC_DIR/audio_engine.py" "$SRC_DIR/ui_3d.py" "$SRC_DIR/themes_3d.py" "$SRC_DIR/icon.png" "$SRC_DIR/hrir" "$SRC_DIR/compat" \
      "$DEB_ROOT/usr/share/dolby-dts-cinema-3d/"

cat > "$DEB_ROOT/usr/bin/dolby-dts-cinema-3d" << 'BIN'
#!/usr/bin/env bash
USER_DIR="$HOME/.local/share/dolby-dts-cinema-3d"
PY_EXEC="python3"
[ -x "$USER_DIR/venv/bin/python" ] && PY_EXEC="$USER_DIR/venv/bin/python"
if ! "$PY_EXEC" -c "import PySide6, numpy, scipy" >/dev/null 2>&1 || ! command -v pactl >/dev/null 2>&1; then
exec bash /usr/share/dolby-dts-cinema-3d/compat/install_universal.sh
fi
exec "$PY_EXEC" /usr/share/dolby-dts-cinema-3d/main.py "$@"
BIN
chmod 755 "$DEB_ROOT/usr/bin/dolby-dts-cinema-3d"
cp "$SRC_DIR/icon.png" "$DEB_ROOT/usr/share/icons/hicolor/256x256/apps/dolby-dts-cinema-3d.png"

cat > "$DEB_ROOT/usr/share/applications/dolby-dts-cinema-3d.desktop" << 'DESK'
[Desktop Entry]
Type=Application
Name=Dolby & DTS Cinema 3D Pro
Comment=Hybrid 5.1 / 7.1 Surround Audio Console for Linux
Exec=dolby-dts-cinema-3d
Icon=dolby-dts-cinema-3d
Terminal=false
Categories=AudioVideo;Audio;Mixer;
DESK

cat > "$DEB_ROOT/DEBIAN/control" << CTRL
Package: dolby-dts-cinema-3d
Version: ${VER}
Section: sound
Priority: optional
Architecture: all
Depends: python3, python3-venv, python3-pip, python3-numpy, python3-scipy
Recommends: libgl1, libegl1, libxkbcommon-x11-0, libxcb-cursor0, pipewire-pulse, pulseaudio-utils
Maintainer: DolphinPS2 <dolphinps2@github.com>
Description: Hybrid 5.1 / 7.1 Surround Audio Console for Linux
 Stereo to 5.1 Cinema upmix and 7.1 HRTF binaural convolver for PipeWire.
CTRL

DEB_FILE="$DIST_DIR/dolby-dts-cinema-3d_${VER}_all.deb"
if command -v dpkg-deb >/dev/null 2>&1; then
dpkg-deb --build --root-owner-group "$DEB_ROOT" "$DEB_FILE" >/dev/null
else
echo "2.0" > "$BUILD_TMP/debian-binary"
tar -czf "$BUILD_TMP/control.tar.gz" -C "$DEB_ROOT/DEBIAN" .
tar -czf "$BUILD_TMP/data.tar.gz" -C "$DEB_ROOT" usr
rm -f "$DEB_FILE"
ar r "$DEB_FILE" "$BUILD_TMP/debian-binary" "$BUILD_TMP/control.tar.gz" "$BUILD_TMP/data.tar.gz" >/dev/null 2>&1
fi

echo "4/5 Сборка Arch пакета..."
if command -v makepkg >/dev/null 2>&1; then
ARCH_BUILD="$BUILD_TMP/arch"
mkdir -p "$ARCH_BUILD/src/Dolby-DTS-Cinema-3D-Pro-${VER}"
cp -r "$SRC_DIR/main.py" "$SRC_DIR/audio_engine.py" "$SRC_DIR/ui_3d.py" "$SRC_DIR/themes_3d.py" "$SRC_DIR/icon.png" "$SRC_DIR/hrir" "$SRC_DIR/compat" \
          "$ARCH_BUILD/src/Dolby-DTS-Cinema-3D-Pro-${VER}/"
sed -e "s/^pkgver=.*/pkgver=${VER}/" -e "s/^source=.*/source=()/" -e "s/^sha256sums=.*/sha256sums=()/" "$SRC_DIR/packaging/aur/PKGBUILD" > "$ARCH_BUILD/PKGBUILD"
(cd "$ARCH_BUILD" && PKGDEST="$DIST_DIR" makepkg -f --noextract --nodeps) || true
fi

echo "5/5 Сборка AppImage..."
APPDIR="$BUILD_TMP/DolbyDTSCinema3D.AppDir"
mkdir -p "$APPDIR/usr/share/dolby-dts-cinema-3d" "$APPDIR/usr/bin"
cp -r "$SRC_DIR/main.py" "$SRC_DIR/audio_engine.py" "$SRC_DIR/ui_3d.py" "$SRC_DIR/themes_3d.py" "$SRC_DIR/icon.png" "$SRC_DIR/hrir" "$SRC_DIR/compat" \
      "$APPDIR/usr/share/dolby-dts-cinema-3d/"
cp "$SRC_DIR/icon.png" "$APPDIR/dolby-dts-cinema-3d.png"
ln -sf dolby-dts-cinema-3d.png "$APPDIR/.DirIcon"

cat > "$APPDIR/dolby-dts-cinema-3d.desktop" << 'ADESK'
[Desktop Entry]
Type=Application
Name=Dolby & DTS Cinema 3D Pro
Comment=Hybrid 5.1 / 7.1 Surround Audio Console for Linux
Exec=AppRun
Icon=dolby-dts-cinema-3d
Terminal=false
Categories=AudioVideo;Audio;Mixer;
ADESK

cat > "$APPDIR/AppRun" << 'APPRUN'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
USER_DIR="$HOME/.local/share/dolby-dts-cinema-3d"
PY_EXEC="python3"
[ -x "$USER_DIR/venv/bin/python" ] && PY_EXEC="$USER_DIR/venv/bin/python"
if ! "$PY_EXEC" -c "import PySide6, numpy, scipy" 2>/dev/null || ! command -v pactl >/dev/null 2>&1; then
"$HERE/usr/share/dolby-dts-cinema-3d/compat/install_universal.sh"
exit 0
fi
exec "$PY_EXEC" "$HERE/usr/share/dolby-dts-cinema-3d/main.py" "$@"
APPRUN
chmod 755 "$APPDIR/AppRun"

APPTOOL="$(command -v appimagetool || true)"
if [ -z "$APPTOOL" ]; then
mkdir -p "$HOME/.cache"
APPTOOL="$HOME/.cache/appimagetool-x86_64.AppImage"
if [ ! -x "$APPTOOL" ]; then
curl --connect-timeout 5 --max-time 20 -fL "https://github.comAppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" -o "$APPTOOL" || rm -f "$APPTOOL"
[ -f "$APPTOOL" ] && chmod +x "$APPTOOL"
fi
fi
if [ -x "$APPTOOL" ]; then
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$APPTOOL" --no-appstream "$APPDIR" "$DIST_DIR/DolbyDTSCinema3D-${VER}-x86_64.AppImage" 
fi

rm -rf "$BUILD_TMP"
echo "✅ Все пакеты собраны в: $DIST_DIR"
ls -lh "$DIST_DIR"
