#!/bin/bash
# Railway start command: a virtual screen for the bot, and the web page
# (server.py) where you upload a CSV and watch the bot type.
set -e
cd "$(dirname "$0")"

# The page is on a public link, so never start it without a password.
: "${DESKTOP_PASSWORD:?Add DESKTOP_PASSWORD in the Railway Variables tab}"

export DISPLAY=:99
export XDG_SESSION_TYPE=x11 # PyAutoGUI cannot take screenshots without this
export WEB_DIR=/tmp/web

# Same font as the screenshots in images/server/
mkdir -p ~/.config/gtk-3.0 ~/Downloads
printf '[Settings]\ngtk-font-name=DejaVu Sans 11\n' > ~/.config/gtk-3.0/settings.ini
touch ~/.Xauthority

# Virtual screen, window manager, and view-only screen sharing (local only)
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &
until [ -e /tmp/.X11-unix/X99 ]; do sleep 0.2; done
openbox &
x11vnc -display :99 -localhost -rfbport 5900 -forever -shared -viewonly -nopw -quiet &

# Our page, plus the noVNC files that draw the screen in it
mkdir -p "$WEB_DIR"
cp -r /usr/share/novnc/. "$WEB_DIR"
cp -r web/. "$WEB_DIR"

exec python server.py
