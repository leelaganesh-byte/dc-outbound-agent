import pytest
from app.compliance.number_policy import normalize_indian_phone, is_valid_caller_id


@pytest.mark.parametrize("raw,expected", [
    ("9876543210",       "+919876543210"),
    ("919876543210",     "+919876543210"),
    ("+919876543210",    "+919876543210"),
    ("09876543210",      None),            # leading 0 — not valid Indian mobile
    ("1234567890",       None),            # starts with 1 — not Indian mobile
    ("+14155552671",     None),            # US number
    ("98765 43210",      "+919876543210"), # with spaces
    ("98765-43210",      "+919876543210"), # with hyphen
    ("6000000000",       "+916000000000"), # starts with 6 — valid
    ("5876543210",       None),            # starts with 5 — invalid
])
def test_normalize(raw, expected):
    assert normalize_indian_phone(raw) == expected


def test_caller_id_valid():
    assert is_valid_caller_id("+919876543210") is True


def test_caller_id_invalid():
    assert is_valid_caller_id("+14155552671") is False
