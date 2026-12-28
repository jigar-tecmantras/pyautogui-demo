"""Web page for Railway: upload a CSV, watch the bot type, download the PDFs."""

import csv
import io
import json
import multiprocessing
import os
import re
import signal
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from websockify.auth_plugins import BasicHTTPAuth
from websockify.websocketproxy import ProxyRequestHandler, WebSocketProxy

BOT_DIR = Path(__file__).resolve().parent
CSV_FILE = BOT_DIR / "invoices.csv"
OUTPUT_DIR = BOT_DIR / "output"

# Every request runs in its own process, so they share the state through files.
# State: idle -> ready (CSV uploaded) -> running -> finished or stopped
STATE_FILE = Path("/tmp/bot-state")
STOP_FILE = Path("/tmp/bot-stop")

FIELDS = ["invoice_no", "customer", "date", "item", "qty", "rate"]  # as in main.py
MAX_BYTES = 200_000
MAX_ROWS = 50


class UploadError(Exception):
    """The CSV has problems. args[0] is the list of messages to show."""


def parse_csv(data):
    """Check an uploaded CSV and return its rows, or raise UploadError."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # Excel on Windows
    if "\0" in text:
        raise UploadError(["This is not a CSV file. In Excel, use Save As > CSV."])

    header = text.split("\n", 1)[0]
    delimiter = ";" if ";" in header and "," not in header else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    try:
        reader.fieldnames = [
            name.strip().lower().replace(" ", "_") for name in reader.fieldnames or []
        ]
        raw_rows = list(reader)
    except csv.Error:
        raise UploadError(["This file could not be read as a CSV."]) from None

    missing = [field for field in FIELDS if field not in reader.fieldnames]
    if missing:
        raise UploadError([f"Missing columns: {', '.join(missing)}."])

    rows, errors, seen = [], [], set()
    for line, raw in enumerate(raw_rows, start=2):
        row = {field: (raw[field] or "").strip() for field in FIELDS}
        if not any(row.values()):
            continue
        errors += [f"Row {line}: {problem}" for problem in find_problems(row, seen)]
        # Every uploaded row gets a new PDF, even if the file says "done".
        rows.append({**row, "status": ""})

    if not rows:
        errors.append("The CSV has no invoices.")
    if len(rows) > MAX_ROWS:
        errors.append(f"The CSV has {len(rows)} invoices. The limit is {MAX_ROWS}.")
    if errors:
        raise UploadError(errors)
    return rows


def find_problems(row, seen):
    """Return what is wrong with one row. Also cleans up qty and rate."""
    problems = [f"{field} is empty." for field in FIELDS if not row[field]]

    # invoice_no becomes the file name, so "/" and similar cannot be allowed.
    number = row["invoice_no"]
    if number and not re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9 ._-]*[A-Za-z0-9])?", number):
        problems.append('invoice_no can only have letters, numbers, "-", "_" and ".".')
    if number and number.lower() in seen:
        problems.append(f"invoice_no {number} is used twice.")
    seen.add(number.lower())

    for field in ("qty", "rate"):
        row[field] = row[field].replace(",", "")
        if row[field] and not re.fullmatch(r"\d+(\.\d+)?", row[field]):
            problems.append(f"{field} must be a number.")

    # PyAutoGUI silently skips characters that are not on the keyboard.
    for field in ("customer", "date", "item"):
        if not re.fullmatch(r"[ -~]*", row[field]):
            problems.append(f"{field} can only have English letters and symbols.")
    return problems


def read_rows():
    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_rows(rows):
    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, [*FIELDS, "status"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make_zip():
    """Pack the PDFs of the uploaded CSV, and the CSV with its status column."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for pdf in sorted(OUTPUT_DIR.glob("*.pdf")):
            archive.write(pdf, pdf.name)
        archive.write(CSV_FILE, "invoices.csv")
    return buffer.getvalue()


def run_bot_when_started():
    """Background process: run main.py each time the state becomes "running"."""
    while True:
        time.sleep(0.3)
        if STATE_FILE.read_text() != "running":
            continue
        bot = subprocess.Popen([sys.executable, str(BOT_DIR / "main.py"), "--auto"])
        while bot.poll() is None:
            if STOP_FILE.exists():
                bot.send_signal(signal.SIGINT)  # lets main.py close its browser
                try:
                    bot.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    bot.kill()
                    bot.wait()
            time.sleep(0.2)
        STATE_FILE.write_text("stopped" if STOP_FILE.exists() else "finished")
        STOP_FILE.unlink(missing_ok=True)


class Handler(ProxyRequestHandler):
    """Adds the bot's pages to websockify, which streams the screen."""

    def reply(self, body, content_type="application/json", status=200, headers=()):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def reply_status(self):
        state = STATE_FILE.read_text()
        self.reply({"state": state, "rows": [] if state == "idle" else read_rows()})

    def do_GET(self):
        path = self.path.split("?")[0]
        if path not in ("/api/status", "/invoices.zip"):
            super().do_GET()  # checks the password too
            return
        self.auth_connection()
        if path == "/api/status":
            self.reply_status()
        elif STATE_FILE.read_text() == "idle":
            self.reply({"errors": ["Upload a CSV first."]}, status=404)
        else:
            disposition = 'attachment; filename="invoices.zip"'
            self.reply(
                make_zip(),
                "application/zip",
                headers=[("Content-Disposition", disposition)],
            )

    def do_POST(self):
        self.auth_connection()
        # Other websites cannot send this header, so they cannot control the bot.
        if self.headers.get("X-Invoice-Bot") != "1":
            self.reply({"errors": ["Request not allowed."]}, status=403)
            return

        running = STATE_FILE.read_text() == "running"
        if self.path == "/api/stop":
            if running:
                STOP_FILE.touch()
            self.reply_status()
        elif running:
            self.reply({"errors": ["The bot is already running."]}, status=409)
        elif self.path == "/api/start":
            if STATE_FILE.read_text() != "idle":
                STATE_FILE.write_text("running")
            self.reply_status()
        elif self.path == "/api/upload":
            self.upload()
        else:
            self.reply({"errors": ["Not found."]}, status=404)

    def upload(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BYTES:
            self.reply({"errors": ["The file is too big (limit 200 KB)."]}, status=413)
            return
        try:
            rows = parse_csv(self.rfile.read(length))
        except UploadError as error:
            self.reply({"errors": error.args[0]}, status=400)
            return
        for old_file in OUTPUT_DIR.iterdir():
            old_file.unlink()
        write_rows(rows)
        STATE_FILE.write_text("ready")
        self.reply_status()


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    STOP_FILE.unlink(missing_ok=True)
    STATE_FILE.write_text("idle")
    multiprocessing.Process(target=run_bot_when_started, daemon=True).start()
    WebSocketProxy(
        RequestHandlerClass=Handler,
        listen_port=int(os.environ.get("PORT", 8080)),
        target_host="localhost",
        target_port=5900,
        web=os.environ["WEB_DIR"],
        file_only=True,
        web_auth=True,
        auth_plugin=BasicHTTPAuth(f"admin:{os.environ['DESKTOP_PASSWORD']}"),
    ).start_server()


if __name__ == "__main__":
    main()
