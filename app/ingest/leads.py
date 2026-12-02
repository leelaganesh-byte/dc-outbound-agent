from __future__ import annotations
import csv
import io
from dataclasses import dataclass
from typing import Iterator
from app.compliance.number_policy import normalize_indian_phone


@dataclass
class RawLead:
    phone: str
    first_name: str
    email: str = ""
    source: str = "csv"
    extra: dict = None

    def __post_init__(self):
        if self.extra is None:
            self.extra = {}


def parse_csv(content: str | bytes, source: str = "csv") -> Iterator[RawLead]:
    """
    Parse a CSV of leads. Accepts 'phone', 'name'/'first_name', 'email' columns.
    Skips rows with invalid phone numbers.
    """
    if isinstance(content, bytes):
        content = content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        raw_phone = row.get("phone") or row.get("mobile") or row.get("Phone") or ""
        phone = normalize_indian_phone(raw_phone.strip())
        if not phone:
            continue
        first_name = (
            row.get("first_name")
            or row.get("firstName")
            or row.get("name")
            or row.get("Name")
            or ""
        ).strip().split()[0]  # first word only — never send full name to LLM
        email = row.get("email") or row.get("Email") or ""
        extra = {k: v for k, v in row.items() if k not in ("phone", "mobile", "first_name", "firstName", "name", "email")}
        yield RawLead(phone=phone, first_name=first_name, email=email, source=source, extra=extra)
