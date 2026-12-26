import csv
from email.message import EmailMessage
import json
from pathlib import Path
import smtplib
from typing import Sequence
from openpyxl import Workbook
from config import PayrollConfig
from payroll_calc import EmployeePayrollSummary, period_end_iso


def write_csv_report(summaries: Sequence[EmployeePayrollSummary], out_path: Path) -> None:
    headers = [
        "emp_id",
        "name",
        "email",
        "hourly_rate",
        "regular_hours",
        "overtime_hours",
        "vacation_hours",
        "sick_hours",
        "stat_hours",
        "unpaid_hours",
        "total_hours",
        "gross_pay",
        "vacation_used_days",
        "vacation_remaining_days",
        "sick_remaining_hours",
        "approval_status",
        "approval_note",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        for s in summaries:
            writer.writerow([
                s.emp_id,
                s.name,
                s.email,
                f"{s.hourly_rate:.2f}",
                f"{s.regular_hours:.2f}",
                f"{s.overtime_hours:.2f}",
                f"{s.type_totals['VACATION']:.2f}",
                f"{s.type_totals['SICK']:.2f}",
                f"{s.type_totals['STAT']:.2f}",
                f"{s.type_totals['UNPAID']:.2f}",
                f"{s.total_hours:.2f}",
                f"{s.gross_pay:.2f}",
                f"{s.vacation_used_days:.2f}",
                f"{s.vacation_remaining_days:.2f}",
                f"{s.sick_remaining_hours:.2f}",
                s.approval_status,
                s.approval_note,
            ])


def write_json_report(summaries: Sequence[EmployeePayrollSummary], period_start: str, out_path: Path) -> None:
    payload = {
        "period_start": period_start,
        "period_end": period_end_iso(period_start),
        "employees": [s.__dict__ for s in summaries],
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_xlsx_report(summaries: Sequence[EmployeePayrollSummary], period_start: str, out_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Payroll Register"
    ws.append([f"Biweekly Payroll Register ({period_start} to {period_end_iso(period_start)})"])
    ws.append([
        "Emp ID", "Name", "Rate", "Reg Hrs", "OT Hrs", "Vac Hrs", "Sick Hrs",
        "Stat Hrs", "Unpaid Hrs", "Total Hrs", "Gross Pay", "Vac Left (d)", "Sick Left (h)", "Status",
    ])
    for s in summaries:
        ws.append([
            s.emp_id, s.name, s.hourly_rate, s.regular_hours, s.overtime_hours,
            s.type_totals["VACATION"], s.type_totals["SICK"], s.type_totals["STAT"],
            s.type_totals["UNPAID"], s.total_hours, s.gross_pay,
            s.vacation_remaining_days, s.sick_remaining_hours, s.approval_status,
        ])
    wb.save(out_path)


def build_approval_email(
    summaries: Sequence[EmployeePayrollSummary],
    period_start: str,
    config: PayrollConfig,
    attachment_path: Path | None = None,
) -> EmailMessage:
    period_end = period_end_iso(period_start)
    msg = EmailMessage()
    msg["From"] = config.from_email
    msg["To"] = config.manager_email
    msg["Subject"] = f"Payroll Timesheet Approval Required ({period_start} to {period_end})"

    lines = [
        f"Please review and approve the payroll timesheets for {period_start} to {period_end}.",
        "",
    ]
    total_gross = 0.0
    for s in summaries:
        total_gross += s.gross_pay
        lines.append(
            f"- {s.name} ({s.emp_id}): {s.total_hours:.2f}h total | Reg {s.regular_hours:.2f}h | "
            f"OT {s.overtime_hours:.2f}h | Vac {s.vacation_used_days:.1f}d used ({s.vacation_remaining_days:.1f}d left) | "
            f"Gross ${s.gross_pay:.2f} [{s.approval_status}]"
        )
    lines.append("")
    lines.append(f"Total Gross Payroll: ${total_gross:.2f}")
    msg.set_content("\n".join(lines))

    if attachment_path and attachment_path.exists():
        msg.add_attachment(
            attachment_path.read_bytes(),
            maintype="application",
            subtype="octet-stream",
            filename=attachment_path.name,
        )
    return msg


def send_or_preview_email(msg: EmailMessage, config: PayrollConfig, dry_run: bool = True, eml_out: Path | None = None) -> None:
    if eml_out:
        eml_out.write_bytes(msg.as_bytes())
    if dry_run:
        print(msg.as_string())
        return
    with smtplib.SMTP(config.smtp_host, config.smtp_port) as server:
        if config.smtp_use_tls:
            server.starttls()
        if config.smtp_user and config.smtp_password:
            server.login(config.smtp_user, config.smtp_password)
        server.send_message(msg)