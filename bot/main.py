import atexit
import csv
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import pyautogui

from dialogs import show_dialog

# --server: run on a server's virtual screen (Railway). Popups are still shown.
# --auto: same, but without popups, because nobody is watching (GitHub Actions).
AUTO = "--auto" in sys.argv
SERVER = AUTO or "--server" in sys.argv

BOT_DIR = Path(__file__).resolve().parent
CSV_FILE = BOT_DIR / "invoices.csv"
# The server has a different font, so it needs its own screenshots.
IMAGES_DIR = BOT_DIR / "images" / ("server" if SERVER else "laptop")
OUTPUT_DIR = BOT_DIR / "output"
DOWNLOADS_DIR = Path.home() / "Downloads"
FORM_URL = "https://pyautogui-demo.vercel.app"
SEARCH_SECONDS = 30 if SERVER else 10
DOWNLOAD_SECONDS = 10

# Same order as the fields in the form.
FIELDS = ["invoice_no", "customer", "date", "item", "qty", "rate"]

# Moving the mouse to a corner of the screen stops the bot.
pyautogui.FAILSAFE = True


def read_rows():
    """B1: return every CSV row; main() skips the ones already done."""
    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def show_result(heading, message, kind):
    """Show a popup, or print the text when running on a server."""
    if AUTO:
        print(f"{heading}\n{message}")
    else:
        show_dialog(heading, message, kind)


def open_server_browser():
    """Open the form in a new browser that closes when the bot ends."""
    width, height = pyautogui.size()
    command = [
        shutil.which("google-chrome") or "chromium",
        # Stops the "Can't update Chrome" popup, which steals the typing.
        "--disable-background-networking",
        "--no-first-run",
        "--no-default-browser-check",
        "--password-store=basic",
        "--window-position=0,0",
        f"--window-size={width},{height}",
        FORM_URL,
    ]
    if os.geteuid() == 0:
        command.insert(1, "--no-sandbox")  # Chrome refuses to run as root without it
    browser = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    atexit.register(browser.terminate)


def open_form(pending_count):
    """B2: ask first, then open the form. Returns False if the user cancels."""
    if not AUTO:
        confirmed = show_dialog(
            "Start the invoice bot?",
            f"Pending invoices: {pending_count}\n\n"
            "Do not touch the mouse or keyboard while it is running. "
            "To stop it, move the mouse to a corner of the screen.",
            kind="question",
            ok_text="Start Bot",
            cancel_text="Cancel",
        )
        if not confirmed:
            return False

    if SERVER:
        open_server_browser()
    else:
        webbrowser.open(FORM_URL)
    return True


def click_image(name):
    """B3: wait for the image to appear on screen, then click its center."""
    # confidence and grayscale allow small differences in text and color.
    position = pyautogui.locateCenterOnScreen(
        str(IMAGES_DIR / name),
        minSearchTime=SEARCH_SECONDS,
        confidence=0.8,
        grayscale=True,
    )
    pyautogui.click(position)


def fill_form(row):
    """B4: type every value, moving to the next field with Tab."""
    # Clicking the "Invoice No" label puts the cursor in the first field.
    click_image("first_field.png")
    for field in FIELDS:
        # A failed row leaves its text in the form, so clear before typing.
        pyautogui.hotkey("ctrl", "a")
        pyautogui.press("backspace")
        pyautogui.write(row[field], interval=0.05)
        pyautogui.press("tab")


def find_downloads(invoice_no):
    """Return this invoice's PDFs in Downloads, including "INV-001 (1).pdf"."""
    return {
        pdf
        for pdf in DOWNLOADS_DIR.glob("*.pdf")
        if pdf.stem == invoice_no or pdf.stem.startswith(f"{invoice_no} (")
    }


def wait_for_pdf(row, old_pdfs):
    """B6: wait for a new PDF and move it to output/. False if none arrives."""
    invoice_no = row["invoice_no"]
    deadline = time.monotonic() + DOWNLOAD_SECONDS
    while time.monotonic() < deadline:
        for pdf in find_downloads(invoice_no) - old_pdfs:
            if pdf.stat().st_size > 0:
                OUTPUT_DIR.mkdir(exist_ok=True)
                shutil.move(pdf, OUTPUT_DIR / f"{invoice_no}.pdf")
                return True
        time.sleep(0.2)
    return False


def save_status(rows):
    """B7: write all rows back to the CSV with their latest status."""
    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Run the bot. Returns the exit code: 0 if every invoice was created."""
    rows = read_rows()
    pending = [row for row in rows if row["status"] != "done"]
    if not pending:
        show_result(
            "Nothing to do",
            "There are no pending invoices in invoices.csv.",
            kind="success",
        )
        return 0

    if not open_form(len(pending)):
        return 0

    try:
        for row in pending:
            fill_form(row)
            old_pdfs = find_downloads(row["invoice_no"])
            click_image("download.png")  # B5
            row["status"] = "done" if wait_for_pdf(row, old_pdfs) else "failed"
            save_status(rows)
    except pyautogui.ImageNotFoundException:
        if AUTO:
            # Nobody can see the server's screen, so keep a picture of it.
            OUTPUT_DIR.mkdir(exist_ok=True)
            pyautogui.screenshot(str(OUTPUT_DIR / "error.png"))
        show_result(
            "Form not found",
            "Could not find the form on the screen. Check that:\n\n"
            "•  the form page has opened\n"
            "•  Chrome is in front\n"
            "•  Chrome zoom is 100%",
            kind="error",
        )
        return 1

    # B8: tell the user the result.
    done = sum(row["status"] == "done" for row in pending)
    failed = len(pending) - done
    message = f"Invoice PDFs created: {done}\nSaved in: bot/output/"
    if failed:
        message += f"\n\nFailed: {failed}. Check invoices.csv."
    show_result(
        "Finished with errors" if failed else "All invoices are ready",
        message,
        kind="warning" if failed else "success",
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
