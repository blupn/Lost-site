#!/usr/bin/env bash
set -euo pipefail
APP_SOURCE="$(cd "$(dirname "$0")" && pwd)"
APP_TARGET="$HOME/.local/share/lostsite-app"
DESKTOP_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_TARGET" "$DESKTOP_DIR"
cp "$APP_SOURCE/lostsite.py" "$APP_SOURCE/requirements.txt" "$APP_SOURCE/run.sh" "$APP_TARGET/"
chmod +x "$APP_TARGET/run.sh"
python3 -m venv "$APP_TARGET/.venv"
"$APP_TARGET/.venv/bin/python" -m pip install --upgrade pip
"$APP_TARGET/.venv/bin/pip" install -r "$APP_TARGET/requirements.txt"
sed "s|__APP_PATH__|$APP_TARGET|g" "$APP_SOURCE/lostsite.desktop.in" > "$DESKTOP_DIR/lostsite.desktop"
chmod +x "$DESKTOP_DIR/lostsite.desktop"
echo "LostSite kuruldu. Uygulama menüsünden açabilirsin."
