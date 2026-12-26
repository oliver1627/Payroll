import sqlite3
from typing import Iterable, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    emp_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL DEFAULT 'EMPLOYEE',
    hourly_rate REAL NOT NULL DEFAULT 25.0,
    vacation_hours REAL NOT NULL DEFAULT 80.0,
    sick_hours REAL NOT NULL DEFAULT 40.0
);

CREATE TABLE IF NOT EXISTS time_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    emp_id TEXT NOT NULL,
    work_date TEXT NOT NULL,
    entry_type TEXT NOT NULL CHECK(entry_type IN ('REGULAR', 'VACATION', 'SICK', 'STAT', 'UNPAID')),
    clock_in TEXT DEFAULT '',
    clock_out TEXT DEFAULT '',
    break_minutes INTEGER NOT NULL DEFAULT 0,
    hours REAL NOT NULL DEFAULT 0.0,
    notes TEXT DEFAULT '',
    FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
);

CREATE TABLE IF NOT EXISTS approvals (
    emp_id TEXT NOT NULL,
    period_start TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'REJECTED')),
    note TEXT DEFAULT '',
    updated_by TEXT DEFAULT '',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (emp_id, period_start),
    FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
);
"""


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def seed_employees(db_path: str) -> None:
    rows = [
        ("E001", "Alex Rivera", "alex@company.org", "EMPLOYEE", 28.0, 80.0, 40.0),
        ("E002", "Sam Chen", "sam@company.org", "EMPLOYEE", 32.5, 96.0, 40.0),
        ("M001", "Jordan Lee", "manager@company.org", "MANAGER", 45.0, 120.0, 48.0),
        ("A001", "Taylor Morgan", "admin@company.org", "ADMIN", 55.0, 120.0, 48.0),
    ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT OR IGNORE INTO employees
                (emp_id, name, email, role, hourly_rate, vacation_hours, sick_hours)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def upsert_entry(db_path: str, entry: dict) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO time_entries
                (emp_id, work_date, entry_type, clock_in, clock_out, break_minutes, hours, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry["emp_id"],
                entry["work_date"],
                entry["entry_type"],
                entry.get("clock_in", ""),
                entry.get("clock_out", ""),
                int(entry.get("break_minutes", 0)),
                float(entry.get("hours", 0.0)),
                entry.get("notes", ""),
            ),
        )


def fetch_employees(db_path: str) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute("SELECT * FROM employees ORDER BY emp_id").fetchall()


def fetch_entries_in_range(db_path: str, start_date: str, end_date: str) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT * FROM time_entries
            WHERE work_date BETWEEN ? AND ?
            ORDER BY emp_id, work_date, id
            """,
            (start_date, end_date),
        ).fetchall()


def fetch_approvals_for_period(db_path: str, period_start: str) -> dict[str, sqlite3.Row]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM approvals WHERE period_start = ?",
            (period_start,),
        ).fetchall()
        return {r["emp_id"]: r for r in rows}


def set_approval(
    db_path: str,
    emp_id: str,
    period_start: str,
    status: str,
    note: str,
    updated_by: str,
    updated_at: str,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO approvals (emp_id, period_start, status, note, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(emp_id, period_start) DO UPDATE SET
                status = excluded.status,
                note = excluded.note,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (emp_id, period_start, status, note, updated_by, updated_at),
        )


def bulk_insert_entries(db_path: str, entries: Iterable[dict]) -> int:
    count = 0
    for entry in entries:
        upsert_entry(db_path, entry)
        count += 1
    return count


def fetch_employee_by_id(db_path: str, emp_id: str) -> Optional[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute("SELECT * FROM employees WHERE emp_id = ?", (emp_id,)).fetchone()