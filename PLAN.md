# PyAutoGUI Invoice Demo: Plan

## Kya banana hai

CSV file me invoices ka data hai. PyAutoGUI ek React form ko insaan ki tarah bharega (mouse aur keyboard se), "Download PDF" par click karega, aur har row ki ek invoice PDF banegi.

**Maksad:** PyAutoGUI ka use dikhana. Isliye form bharne ka kaam PyAutoGUI se hi karna hai, Playwright ya `python-docx` se nahi.

Ye ek alag demo project hai. AgentOS-BE se iska koi connection nahi hai.

## Flow

```
1. Python invoices.csv padhe
            ↓
2. "Bot start karu?" message box, phir browser me form khule
            ↓
3. PyAutoGUI pehle field par click kare
            ↓
4. Value type kare → Tab → agla field (6 fields tak)
            ↓
5. "Download PDF" button par click kare
            ↓
6. Python check kare ki PDF Downloads me aayi (max 10 sec wait)
            ↓
7. PDF ko bot/output/ me move kare, CSV me status likhe
            ↓
8. Form khud reset ho → agli row → end me "Ho gaya" message
```

**Kaun kya karega**

- **React form:** total nikalna, PDF banana, download ke baad reset hona
- **PyAutoGUI:** click, typing, `Tab`, button dhoondna, message box
- **Normal Python:** CSV padhna/likhna, browser kholna, PDF check aur move karna

## Folder structure

```
pyautogui-invoice-demo/
  PLAN.md
  invoice-form/          React + Vite
    src/App.jsx          form + PDF download
  bot/
    venv/                bot ka Python venv (yahi use karna hai)
    invoices.csv         data
    main.py              PyAutoGUI script
    dialogs.py           bot ke popup (tkinter)
    images/              field aur button ke screenshots
    output/              taiyar PDFs
  venv/                  extra, khali hai, use nahi hota
```

## Abhi tak ka status (24-12-2026)

**Ho gaya**

- [x] `python3-tk` aur `scrot` installed
- [x] `bot/venv` me PyAutoGUI 0.9.54 installed, import chal raha hai, screen 1920x1080
- [x] `invoice-form` Vite project bana, `jspdf` installed
- [x] `bot/invoices.csv` bani, 3 sample rows ke saath
- [x] `invoice-form/src/App.jsx`: form bana (A1 se A4), teeno sample rows se test kiya
- [x] `bot/main.py`: B1 se B8 bana, asli desktop par teeno rows chali
- [x] `bot/images/`: `laptop/` aur `server/` ke alag screenshots, kyunki dono ka font alag hai
- [x] Form Vercel par live: https://pyautogui-demo.vercel.app
- [x] Bot GitHub Actions par (`.github/workflows/invoice-bot.yml`): chal raha hai
- [x] Bot Railway par (`bot/railpack.json`, `bot/start.sh`)
- [x] Web page (`bot/server.py`, `bot/web/`): CSV upload, live screen, ZIP download
- [x] `bot/output/`: pehli PDF aane par bot khud banata hai

**Laptop:** Ubuntu, GNOME, X11, Python 3.10, Node 24, Google Chrome

## CSV format

```csv
invoice_no,customer,date,item,qty,rate,status
INV-001,Rahul Traders,24-12-2026,Website Design,1,15000,
```

`status` shuru me khali hota hai. Bot usme `done` ya `failed` likhta hai.

## Part A: Form (`invoice-form/src/App.jsx`)

Pehle ye banana hai, kyunki bot test karne ke liye chalta hua form chahiye.

- [x] **A1:** 6 fields, isi order me: invoice_no, customer, date, item, qty, rate. Check: `Tab` sahi order me jaye.
- [x] **A2:** Total form khud nikale (`qty × rate`). Check: 2 aur 3000 par 6000 dikhe.
- [x] **A3:** "Download PDF" button, `jsPDF` se. File ka naam `<invoice_no>.pdf`. Check: `INV-001.pdf` Downloads me aaye, print dialog na khule.
- [x] **A4:** Download ke baad form khali ho aur cursor pehle field me aaye.

## Part B: Bot (`bot/main.py`)

- [x] **B1:** CSV padho, `done` wali rows chhodo (`csv`)
- [x] **B2:** "Start the invoice bot?" pucho, phir form kholo (`show_dialog()`, `webbrowser`)
- [x] **B3:** Pehle field ko screen par dhoond kar click karo (`locateCenterOnScreen()`, `click()`)
- [x] **B4:** Value type karo, `Tab` dabao, 6 fields tak (`write()`, `press("tab")`)
- [x] **B5:** "Download PDF" button dhoond kar click karo (`locateCenterOnScreen()`, `click()`)
- [x] **B6:** PDF ka wait karo (max 10 sec), phir `output/` me move karo (`pathlib`, `shutil`)
- [x] **B7:** CSV me `done` ya `failed` likho (`csv`)
- [x] **B8:** End me result ka popup dikhao (`show_dialog()`)

B3 aur B5 ke liye pehle field aur button ke chhote screenshots `bot/images/` me chahiye. Ye Part A poora hone ke baad lena.

### `main.py` ka structure

```python
def read_rows(): ...           # B1
def open_form(): ...           # B2
def click_image(name): ...     # B3, B5
def fill_form(row): ...        # B4 (shuru me B3 wala click)
def wait_for_pdf(row): ...     # B6
def save_status(rows): ...     # B7

def main():
    rows = read_rows()
    open_form()
    for row in rows:
        if row["status"] == "done":
            continue
        fill_form(row)
        click_image("download.png")
        row["status"] = "done" if wait_for_pdf(row) else "failed"
        save_status(rows)
    pyautogui.alert("Ho gaya")
```

## Dhyan rakhne wali baatein

- **Date normal text field ho**, browser ka date picker nahi. Usme typing gadbad kar sakti hai.
- **`Rs.` likhna, `₹` nahi.** PyAutoGUI `₹` theek se type nahi karta, aur jsPDF ke default font me bhi ye nahi hai.
- **Sirf pehle field par click**, baaki fields `Tab` se. Fixed x, y coordinates use nahi karne.
- **Browser ka zoom 100% rakhna**, warna `images/` wale screenshots match nahi honge. Font aur rang ka thoda farak chalega (`confidence=0.8`, `opencv-python-headless`).
- **Downloads me purani `INV-001.pdf` ho to chalega.** Bot sirf nayi aayi file uthata hai, purani wahin rehti hai.
- **`pyautogui.FAILSAFE` on rakhna.** Mouse ko screen ke corner me le jane se bot ruk jata hai.
- **Bot chalte waqt mouse/keyboard mat chhuna.**
- **Bot se pehle Chrome khula rakhna aur uske popup ("Can't update Chrome") band kar dena**, warna typing popup me ja sakti hai.

## Kaise chalana hai

**Laptop par** (form Vercel se khulta hai, `npm run dev` nahi chahiye):

```bash
cd ~/Documents/pyautogui-invoice-demo/bot
venv/bin/python main.py
```

**GitHub par:** Actions → Invoice bot → Run workflow. PDFs us run ke page par "Artifacts" me milti hain, aur status `invoices.csv` me commit ho jata hai.

**Railway par:** https://pyautogui-demo-production.up.railway.app kholo (username `admin`, password Railway ke `DESKTOP_PASSWORD` me). CSV upload karo, Start Bot dabao, bot ko live dekho. PDFs ka ZIP khud download hota hai. Service ka Root Directory `/bot` hai.

Form ka code badalna ho to `invoice-form` me `npm run dev` chalao, aur `bot/main.py` me `FORM_URL` ko `http://localhost:5173` karo.

## Testing

1. Form haath se bharo aur PDF download karo
2. Bot ko sirf 1 row par chalao
3. Teeno rows par chalao: `output/` me 3 PDFs aur CSV me 3 `done` aane chahiye

## Baad me (version 1 me nahi)

- Ek invoice me multiple items (`jspdf-autotable`)
- CSV ki jagah Excel file (`openpyxl`)
