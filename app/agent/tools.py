from __future__ import annotations
"""
Agent tool definitions for GHL write-back and appointment booking.
These are called by the agent state machine, not the LLM directly.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class BookAppointmentArgs:
    lead_id: str
    client_id: str
    datetime_str: str           # ISO8601 from LLM output
    calendar_id: str
    notes: str = ""


@dataclass
class UpdateCRMArgs:
    lead_id: str
    client_id: str
    stage: str
    disposition: str
    transcript: str
    summary: str
    qual_answers: dict[str, Any]


async def book_appointment(args: BookAppointmentArgs, ghl) -> str | None:
    """Create a GHL appointment. Returns appointment ID or None."""
    try:
        appt_dt = datetime.fromisoformat(args.datetime_str)
    except ValueError:
        return None
    result = await ghl.create_appointment(
        calendar_id=args.calendar_id,
        contact_id=args.lead_id,
        start_time=appt_dt.isoformat(),
        notes=args.notes,
    )
    return result.get("id")


async def update_crm(args: UpdateCRMArgs, ghl) -> None:
    """Add a note and update opportunity stage in GHL."""
    note_body = (
        f"AI Call — {args.disposition}\n\n"
        f"Summary: {args.summary}\n\n"
        f"Transcript:\n{args.transcript[:2000]}"
    )
    await ghl.add_note(contact_id=args.lead_id, body=note_body)
    if args.stage:
        await ghl.update_opportunity_stage(
            contact_id=args.lead_id,
            stage=args.stage,
        )
