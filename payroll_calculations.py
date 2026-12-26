from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable


def parse_iso_date(value: str) -> date:
    return date.fromisoformat(value)


def period_end_iso(period_start: str) -> str:
    return (parse_iso_date(period_start) + timedelta(days=13)).isoformat()


def shift_hours(clock_in: str, clock_out: str, break_minutes: int) -> float:
    if not clock_in or not clock_out:
        return 0.0
    sh, sm = map(int, clock_in.split(":"))
    eh, em = map(int, clock_out.split(":"))
    start_min = sh * 60 + sm
    end_min = eh * 60 + em
    if end_min <= start_min:
        end_min += 24 * 60
    net_minutes = max(0, end_min - start_min - int(break_minutes or 0))
    return round(net_minutes / 60.0, 2)


def effective_entry_hours(entry: dict) -> float:
    if entry["entry_type"] == "REGULAR" and entry.get("clock_in") and entry.get("clock_out"):
        return shift_hours(entry["clock_in"], entry["clock_out"], int(entry.get("break_minutes", 0)))
    return round(float(entry.get("hours", 0.0)), 2)


@dataclass
class EmployeePayrollSummary:
    emp_id: str
    name: str
    email: str
    hourly_rate: float
    type_totals: dict[str, float]
    regular_hours: float
    overtime_hours: float
    paid_leave_hours: float
    total_hours: float
    gross_pay: float
    vacation_used_days: float
    vacation_remaining_days: float
    sick_used_hours: float
    sick_remaining_hours: float
    approval_status: str
    approval_note: str


def summarize_employee(
    employee: dict,
    entries: Iterable[dict],
    approval_status: str,
    approval_note: str,
    ot_multiplier: float,
    daily_ot_threshold: float,
    regular_cap: float,
    vacation_hours_per_day: float,
) -> EmployeePayrollSummary:
    type_totals = {"REGULAR": 0.0, "VACATION": 0.0, "SICK": 0.0, "STAT": 0.0, "UNPAID": 0.0}
    daily_regular: dict[str, float] = {}

    for entry in entries:
        etype = entry["entry_type"]
        hrs = effective_entry_hours(entry)
        type_totals[etype] = round(type_totals.get(etype, 0.0) + hrs, 2)
        if etype == "REGULAR":
            d = entry["work_date"]
            daily_regular[d] = round(daily_regular.get(d, 0.0) + hrs, 2)

    if daily_ot_threshold >= 0:
        reg_hours = 0.0
        daily_ot = 0.0
        for hrs in daily_regular.values():
            reg_hours += min(hrs, daily_ot_threshold)
            daily_ot += max(0.0, hrs - daily_ot_threshold)
        reg_hours = round(min(reg_hours, regular_cap), 2)
        daily_ot = round(daily_ot, 2)
    else:
        reg_hours = round(min(type_totals["REGULAR"], regular_cap), 2)
        daily_ot = 0.0

    cap_ot = max(0.0, type_totals["REGULAR"] - reg_hours)
    ot_hours = round(max(daily_ot, cap_ot), 2)
    paid_leave = round(type_totals["VACATION"] + type_totals["SICK"] + type_totals["STAT"], 2)
    total_hours = round(type_totals["REGULAR"] + paid_leave + type_totals["UNPAID"], 2)

    rate = float(employee["hourly_rate"])
    gross_pay = round(((reg_hours + paid_leave) * rate) + (ot_hours * rate * ot_multiplier), 2)

    vac_alloc_days = float(employee["vacation_hours"]) / vacation_hours_per_day
    vac_used_days = type_totals["VACATION"] / vacation_hours_per_day
    vac_rem_days = max(0.0, round(vac_alloc_days - vac_used_days, 2))

    sick_alloc = float(employee["sick_hours"])
    sick_used = type_totals["SICK"]
    sick_rem = max(0.0, round(sick_alloc - sick_used, 2))

    return EmployeePayrollSummary(
        emp_id=employee["emp_id"],
        name=employee["name"],
        email=employee["email"],
        hourly_rate=rate,
        type_totals=type_totals,
        regular_hours=reg_hours,
        overtime_hours=ot_hours,
        paid_leave_hours=paid_leave,
        total_hours=total_hours,
        gross_pay=gross_pay,
        vacation_used_days=round(vac_used_days, 2),
        vacation_remaining_days=vac_rem_days,
        sick_used_hours=round(sick_used, 2),
        sick_remaining_hours=sick_rem,
        approval_status=approval_status,
        approval_note=approval_note,
    )