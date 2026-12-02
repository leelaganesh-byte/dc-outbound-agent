import pytest
from app.compliance.hours import is_calling_allowed
from app.compliance.disclosure import get_disclosure_text, get_greeting
from app.compliance.number_policy import normalize_indian_phone
from app.agent.guardrails import check_dnc_request, extract_appointment, extract_disposition


def test_disclosure_hindi():
    text = get_disclosure_text("hi-IN")
    assert len(text) > 10
    assert "AI" in text or "असिस्टेंट" in text


def test_disclosure_english():
    text = get_disclosure_text("en-IN")
    assert "AI" in text
    assert "recorded" in text


def test_greeting_hindi():
    assert get_greeting("hi-IN") == "नमस्ते"


def test_greeting_english():
    assert get_greeting("en-IN") == "Hello"


def test_dnc_detection():
    assert check_dnc_request("Please remove me from your list")
    assert check_dnc_request("मुझे नहीं चाहिए")
    assert check_dnc_request("Not interested")
    assert not check_dnc_request("Tell me more about your services")


def test_appointment_extraction():
    text = "Great, I'll book you in. [APPOINTMENT: 2026-12-05T10:00:00+05:30]"
    dt = extract_appointment(text)
    assert dt == "2026-12-05T10:00:00+05:30"


def test_disposition_extraction():
    text = "Thanks for your time! [DISPOSITION: appointment_booked]"
    d = extract_disposition(text)
    assert d == "appointment_booked"


def test_no_appointment():
    assert extract_appointment("No appointment here") is None
