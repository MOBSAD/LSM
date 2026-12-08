import pytest

from lsm.timeparse import parse_time_loose


@pytest.mark.parametrize("text,expected", [
    ("9", 540), ("09", 540), ("930", 570), ("0930", 570), ("9:30", 570),
    ("9h30", 570), ("9.30", 570), ("9h", 540), ("24:00", 1440), ("0", 0),
])
def test_valid(text, expected):
    assert parse_time_loose(text) == expected


@pytest.mark.parametrize("text", ["", "  ", "abc", "25:00", "9:75", "24:30", "12345", "9:3x"])
def test_invalid(text):
    assert parse_time_loose(text) is None
