# Email Setup Guide

This guide explains how to configure, test, and troubleshoot email delivery for the **Biweekly Payroll Time Management** project.

---

## How Email Works Across the Project

- **Python CLI (`exporters.py` + `config.py`):** Builds an RFC-5322 `EmailMessage` (with optional CSV attachment), can write a `.eml` preview file, and can send live mail over SMTP via `smtplib`.
- **Web Preview (`index.html`):** Browser-only. It does **not** connect to an SMTP server; instead, it previews and downloads `.eml` files locally.

---

## 1. Configure `.env` for SMTP

Copy `.env.example` to `.env` (if you haven't already) and set the SMTP variables:

```ini
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=payroll@company.org
SMTP_PASSWORD=your-app-password-or-token
SMTP_USE_TLS=true
FROM_EMAIL=payroll@company.org
MANAGER_EMAIL=manager@company.org
```

### Common Provider Examples

- **Gmail / Google Workspace:**
  - `SMTP_HOST=smtp.gmail.com`
  - `SMTP_PORT=587`
  - `SMTP_USE_TLS=true`
  - Use a **Google App Password** (2-Step Verification required).
- **Microsoft 365 / Outlook:**
  - `SMTP_HOST=smtp.office365.com`
  - `SMTP_PORT=587`
  - `SMTP_USE_TLS=true`
- **Local Dev / Mailpit / MailHog:**
  - `SMTP_HOST=localhost`
  - `SMTP_PORT=1025`
  - `SMTP_USE_TLS=false`
  - Leave `SMTP_USER` and `SMTP_PASSWORD` blank if unauthenticated.

---

## 2. Test Safely with `--dry-run` and `.eml`

Before sending real emails, verify the message headers, summary lines, and attachment locally:

```bash
python cli.py report \
  --db payroll.db \
  --start 2026-12-21 \
  --csv-out payroll_register.csv \
  --email-manager \
  --eml-out approval_preview.eml \
  --dry-run
```

---

## 3. Send Live Approval Emails

Once `.env` and `--dry-run` look good, omit `--dry-run`:

```bash
python cli.py report \
  --db payroll.db \
  --start 2026-12-21 \
  --csv-out payroll_register.csv \
  --email-manager
```

---

## 4. Troubleshooting

- **Authentication failures:** Confirm you are using an app password or SMTP credential rather than an interactive SSO login.
- **STARTTLS / port mismatches:** Port `587` typically uses `SMTP_USE_TLS=true`. Local mock servers usually use `SMTP_USE_TLS=false`.
- **Missing attachment:** Pass `--csv-out payroll_register.csv` on the same `report` command so `build_approval_email()` has a file to attach.