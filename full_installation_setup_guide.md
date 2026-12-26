# Full Installation & Setup Guide

This guide covers installing and running both parts of the **Biweekly Payroll Time Management** project:
1. **Python + SQLite CLI** (`cli.py`, `db.py`, `payroll_calc.py`, `exporters.py`, `config.py`)
2. **Interactive Web Preview** (`index.html`)

---

## Prerequisites

- **Python 3.10+** (verify with `python --version` or `python3 --version`)
- **pip** (included with Python)
- **Modern web browser** (for `index.html`)

---

## Part 1: Python + SQLite CLI Setup

### 1. Project Layout

Ensure your project directory contains:

```text
biweekly_payroll/
├── cli.py
├── config.py
├── db.py
├── exporters.py
├── payroll_calc.py
├── requirements.txt
├── .env.example
└── index.html
```

### 2. Create & Activate a Virtual Environment

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and update the payroll policy and SMTP settings as needed:

**macOS / Linux:**
```bash
cp .env.example .env
```

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

Key settings in `.env`:
- `PAYROLL_DB_PATH` — SQLite file path (default: `payroll.db`)
- `DEFAULT_HOURLY_RATE`, `OT_MULTIPLIER`, `DAILY_OT_THRESHOLD`, `REGULAR_HOURS_CAP`
- `VACATION_HOURS_PER_DAY` — default `8.0`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS`, `FROM_EMAIL`, `MANAGER_EMAIL`

### 5. Initialize the Database & Seed Users

```bash
python cli.py init --db payroll.db
```

### 6. Import Sample Time Entries (Optional)

Create a `sample_entries.csv` file with headers:
`emp_id,work_date,entry_type,clock_in,clock_out,break_minutes,hours,notes`

Then import:
```bash
python cli.py import-csv --db payroll.db --csv sample_entries.csv
```

### 7. Generate Reports, Exports & Email Previews

```bash
python cli.py report \
  --db payroll.db \
  --start 2026-12-21 \
  --csv-out payroll_register.csv \
  --json-out payroll_register.json \
  --xlsx-out payroll_register.xlsx \
  --email-manager \
  --eml-out approval_preview.eml \
  --dry-run
```

Remove `--dry-run` only when your `.env` SMTP credentials are configured and tested.

### 8. Record Manager Approvals

```bash
python cli.py approve \
  --db payroll.db \
  --emp-id E001 \
  --start 2026-12-21 \
  --status APPROVED \
  --note "Verified hours" \
  --by "manager@company.org"
```

---

## Part 2: Web Preview (`index.html`)

### Option A: Local Static Server (Recommended)

```bash
python -m http.server 8080
```

Open `http://localhost:8080/index.html` in your browser.

### Option B: Direct File Open

Double-click `index.html` to open it in a browser (note: some browsers restrict `localStorage` or clipboard actions on `file://` URLs).

### Demo Accounts (Default Password: `demo123`)

- **Employee:** `alex@company.org` / `sam@company.org`
- **Manager:** `manager@company.org`
- **Admin:** `admin@company.org`

---

## Troubleshooting

- **`ModuleNotFoundError: No module named 'dotenv'` or `'openpyxl'`:** Confirm `.venv` is activated and re-run `pip install -r requirements.txt`.
- **SMTP TLS / Auth errors:** Verify `SMTP_HOST`, `SMTP_PORT`, `SMTP_USE_TLS`, and app-password credentials in `.env`, or use `--dry-run --eml-out preview.eml` for offline verification.
- **Stale browser state in `index.html`:** Sign in as `ADMIN` and click **Reset Sample Data** in the Admin Console.