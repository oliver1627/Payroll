from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class PayrollConfig:
    db_path: str = os.getenv("PAYROLL_DB_PATH", "payroll.db")
    default_hourly_rate: float = float(os.getenv("DEFAULT_HOURLY_RATE", "25.00"))
    ot_multiplier: float = float(os.getenv("OT_MULTIPLIER", "1.5"))
    daily_ot_threshold: float = float(os.getenv("DAILY_OT_THRESHOLD", "8.0"))
    regular_hours_cap: float = float(os.getenv("REGULAR_HOURS_CAP", "80.0"))
    vacation_hours_per_day: float = float(os.getenv("VACATION_HOURS_PER_DAY", "8.0"))

    smtp_host: str = os.getenv("SMTP_HOST", "smtp.example.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_use_tls: bool = _get_bool("SMTP_USE_TLS", True)
    from_email: str = os.getenv("FROM_EMAIL", "payroll@company.org")
    manager_email: str = os.getenv("MANAGER_EMAIL", "manager@company.org")


CONFIG = PayrollConfig()