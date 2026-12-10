#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
mkdir -p ~/.local/share/applications
printf "[Desktop Entry]\nName=Dolby & DTS Cinema 3D Pro\nComment=Hybrid 5.1/7.1 Audio Console\nExec=\"%s/run.sh\"\nIcon=%s/icon.png\nTerminal=false\nType=Application\nCategories=AudioVideo;Audio;Mixer;\n" "$DIR" "$DIR" > ~/.local/share/applications/dolby-dts-cinema-3d.desktop
chmod +x "$DIR/run.sh"
echo "Готово!"
