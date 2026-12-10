#!/usr/bin/env bash
set -e

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"
DEST="$HOME/.local/share/dolby-dts-cinema-3d"
BIN="$HOME/.local/bin"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/256x256/apps"

run_root() {
    if [ "$(id -u)" -eq 0 ]; then
        bash -c "$1"
    elif command -v pkexec >/dev/null 2>&1 && [ -n "$DISPLAY$WAYLAND_DISPLAY" ]; then
        pkexec bash -c "$1" || sudo bash -c "$1" || true
    else
        sudo bash -c "$1" || true
    fi
}

if command -v pacman >/dev/null 2>&1; then
    run_root "pacman -Sy --noconfirm --needed python pyside6 python-numpy python-scipy pipewire-pulse"
elif command -v apt-get >/dev/null 2>&1; then
    run_root "apt-get update && apt-get install -y python3 python3-pyside6.qtwidgets python3-pyside6.qtgui python3-pyside6.qtcore python3-numpy python3-scipy pipewire-pulse libxcb-cursor0 libgl1 curl tar xz-utils || true"
elif command -v dnf >/dev/null 2>&1; then
    run_root "dnf install -y python3 python3-pyside6.qtwidgets python3-pyside6.qtgui python3-pyside6.qtcore python3-numpy python3-scipy pipewire-pulseaudio || true"
elif command -v zypper >/dev/null 2>&1; then
    run_root "zypper install -y python3 python3-pyside6 python3-numpy python3-scipy pipewire-pulseaudio || true"
fi

mkdir -p "$DEST" "$BIN" "$APPS" "$ICONS"
if [ "$SRC" != "$DEST" ]; then
    cp -r "$SRC/main.py" "$SRC/audio_engine.py" "$SRC/ui_3d.py" "$SRC/themes_3d.py" "$SRC/icon.png" "$SRC/hrir" "$SRC/compat" "$DEST/"
fi

PY="python3"
[ -x "$DEST/venv/bin/python" ] && PY="$DEST/venv/bin/python"

if ! "$PY" -c "import PySide6, numpy, scipy" >/dev/null 2>&1; then
    python3 -m venv "$DEST/venv" || true
    if [ -x "$DEST/venv/bin/pip" ]; then
        "$DEST/venv/bin/pip" install --upgrade pip
        "$DEST/venv/bin/pip" install PySide6 numpy scipy
        PY="$DEST/venv/bin/python"
    fi
fi

cat > "$BIN/dolby-dts-cinema-3d" << LAUNCH
#!/usr/bin/env bash
cd "$DEST"
exec "$PY" "$DEST/main.py" "\$@"
LAUNCH
chmod +x "$BIN/dolby-dts-cinema-3d"
cp "$DEST/icon.png" "$ICONS/dolby-dts-cinema-3d.png"

cat > "$APPS/dolby-dts-cinema-3d.desktop" << DESK
[Desktop Entry]
Type=Application
Name=Dolby & DTS Cinema 3D Pro
Comment=Hybrid 5.1 / 7.1 Surround Audio Console for Linux
Exec=$BIN/dolby-dts-cinema-3d
Icon=dolby-dts-cinema-3d
Terminal=false
Categories=AudioVideo;Audio;Mixer;
DESK

echo "Установка завершена!"
[ -n "$DISPLAY$WAYLAND_DISPLAY" ] && nohup "$BIN/dolby-dts-cinema-3d" >/tmp/dolby-3d.log 2>&1 &
