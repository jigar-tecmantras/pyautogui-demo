#!/bin/bash
# Railway start command: runs the bot on a virtual desktop that you can watch
# and control from a web browser.
set -e
cd "$(dirname "$0")"

# The desktop is on a public link, so never start it without a password.
: "${DESKTOP_PASSWORD:?Add DESKTOP_PASSWORD in the Railway Variables tab}"

export DISPLAY=:99
export XDG_SESSION_TYPE=x11 # PyAutoGUI cannot take screenshots without this
WEB_DIR=/tmp/web
FIRST_CSV=/tmp/invoices.csv

# Same font as the screenshots in images/server/
mkdir -p ~/.config/gtk-3.0 ~/Downloads output
printf '[Settings]\ngtk-font-name=DejaVu Sans 11\n' > ~/.config/gtk-3.0/settings.ini
touch ~/.Xauthority

# Virtual screen, window manager, and screen sharing (local only)
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &
until [ -e /tmp/.X11-unix/X99 ]; do sleep 0.2; done
openbox &
x11vnc -display :99 -localhost -rfbport 5900 -forever -shared -nopw -quiet &

# Web page that shows the screen; the PDFs are at /invoices/
mkdir -p "$WEB_DIR"
cp -r /usr/share/novnc/. "$WEB_DIR"
ln -sfn "$PWD/output" "$WEB_DIR/invoices"
echo '<meta http-equiv="refresh" content="0; url=vnc.html?autoconnect=true&resize=scale">' > "$WEB_DIR/index.html"

# Every round starts from the CSV in the repo, so the demo can be repeated.
cp invoices.csv "$FIRST_CSV"
while true; do
  cp "$FIRST_CSV" invoices.csv
  python main.py --server || true
  sleep 2
done &

exec websockify --web "$WEB_DIR" --web-auth --auth-plugin BasicHTTPAuth \
  --auth-source "admin:$DESKTOP_PASSWORD" "0.0.0.0:${PORT:-8080}" localhost:5900
