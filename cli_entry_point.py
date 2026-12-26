import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
from config import CONFIG
from db import (
    bulk_insert_entries,
    fetch_approvals_for_period,
    fetch_employee_by_id,
    fetch_employees,
    fetch_entries_in_range,
    init_db,
    seed_employees,
    set_approval,
)
from exporters import (
    build_approval_email,
    send_or_preview_email,
    write_csv_report,
    write_json_report,
    write_xlsx_report,
)
from payroll_calc import period_end_iso, summarize_employee


def cmd_init(args: argparse.Namespace) -> None:
    init_db(args.db)
    seed_employees(args.db)
    print(f"Initialized database and seeded demo users at {args.db}")


def cmd_import_csv(args: argparse.Namespace) -> None:
    init_db(args.db)
    seed_employees(args.db)
    csv_path = Path(args.csv)
    entries = []
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            entries.append({
                "emp_id": row["emp_id"].strip(),
                "work_date": row["work_date"].strip(),
                "entry_type": row["entry_type"].strip().upper(),
                "clock_in": (row.get("clock_in") or "").strip(),
                "clock_out": (row.get("clock_out") or "").strip(),
                "break_minutes": int(row.get("break_minutes") or 0),
                "hours": float(row.get("hours") or 0.0),
                "notes": (row.get("notes") or "").strip(),
            })
    count = bulk_insert_entries(args.db, entries)
    print(f"Imported {count} time entries from {csv_path}")


def cmd_report(args: argparse.Namespace) -> None:
    init_db(args.db)
    seed_employees(args.db)
    start = args.start
    end = period_end_iso(start)

    employees = [dict(r) for r in fetch_employees(args.db) if r["role"] == "EMPLOYEE"]
    entries = [dict(r) for r in fetch_entries_in_range(args.db, start, end)]
    approvals = fetch_approvals_for_period(args.db, start)

    entries_by_emp: dict[str, list[dict]] = {e["emp_id"]: [] for e in employees}
    for e in entries:
        if e["emp_id"] in entries_by_emp:
            entries_by_emp[e["emp_id"]].append(e)

    summaries = []
    for emp in employees:
        appr = approvals.get(emp["emp_id"])
        status = appr["status"] if appr else "DRAFT"
        note = appr["note"] if appr else ""
        summaries.append(
            summarize_employee(
                employee=emp,
                entries=entries_by_emp.get(emp["emp_id"], []),
                approval_status=status,
                approval_note=note,
                ot_multiplier=args.ot_mult,
                daily_ot_threshold=args.daily_ot,
                regular_cap=args.cap,
                vacation_hours_per_day=CONFIG.vacation_hours_per_day,
            )
        )

    csv_out = Path(args.csv_out) if args.csv_out else None
    if csv_out:
        write_csv_report(summaries, csv_out)
        print(f"Wrote CSV: {csv_out}")
    if args.json_out:
        write_json_report(summaries, start, Path(args.json_out))
        print(f"Wrote JSON: {args.json_out}")
    if args.xlsx_out:
        write_xlsx_report(summaries, start, Path(args.xlsx_out))
        print(f"Wrote XLSX: {args.xlsx_out}")

    if args.email_manager:
        msg = build_approval_email(summaries, start, CONFIG, attachment_path=csv_out)
        eml_out = Path(args.eml_out) if args.eml_out else None
        send_or_preview_email(msg, CONFIG, dry_run=args.dry_run, eml_out=eml_out)


def cmd_approve(args: argparse.Namespace) -> None:
    init_db(args.db)
    if not fetch_employee_by_id(args.db, args.emp_id):
        raise SystemExit(f"Unknown emp_id: {args.emp_id}")
    now_iso = datetime.now(timezone.utc).isoformat()
    set_approval(
        db_path=args.db,
        emp_id=args.emp_id,
        period_start=args.start,
        status=args.status,
        note=args.note,
        updated_by=args.by,
        updated_at=now_iso,
    )
    print(f"Updated {args.emp_id} for {args.start} -> {args.status}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Biweekly Payroll CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize SQLite DB and seed users")
    p_init.add_argument("--db", default=CONFIG.db_path)
    p_init.set_defaults(func=cmd_init)

    p_imp = sub.add_parser("import-csv", help="Import time entries CSV")
    p_imp.add_argument("--db", default=CONFIG.db_path)
    p_imp.add_argument("--csv", required=True)
    p_imp.set_defaults(func=cmd_import_csv)

    p_rep = sub.add_parser("report", help="Compute payroll summary and export")
    p_rep.add_argument("--db", default=CONFIG.db_path)
    p_rep.add_argument("--start", required=True, help="Period start YYYY-MM-DD")
    p_rep.add_argument("--ot-mult", type=float, default=CONFIG.ot_multiplier)
    p_rep.add_argument("--daily-ot", type=float, default=CONFIG.daily_ot_threshold)
    p_rep.add_argument("--cap", type=float, default=CONFIG.regular_hours_cap)
    p_rep.add_argument("--csv-out", default="")
    p_rep.add_argument("--json-out", default="")
    p_rep.add_argument("--xlsx-out", default="")
    p_rep.add_argument("--email-manager", action="store_true")
    p_rep.add_argument("--eml-out", default="")
    p_rep.add_argument("--dry-run", action="store_true")
    p_rep.set_defaults(func=cmd_report)

    p_app = sub.add_parser("approve", help="Set approval status for an employee period")
    p_app.add_argument("--db", default=CONFIG.db_path)
    p_app.add_argument("--emp-id", required=True)
    p_app.add_argument("--start", required=True)
    p_app.add_argument("--status", required=True, choices=["DRAFT", "PENDING_APPROVAL", "APPROVED", "REJECTED"])
    p_app.add_argument("--note", default="")
    p_app.add_argument("--by", default="manager@company.org")
    p_app.set_defaults(func=cmd_approve)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()