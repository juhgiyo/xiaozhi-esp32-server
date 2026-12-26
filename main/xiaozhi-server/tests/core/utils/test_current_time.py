"""Tests for core/utils/current_time.py.

Uses freezegun to control `datetime.now()` so the tests don't flake
around midnight, and to verify the weekday/lunar mapping logic.
"""
from datetime import datetime

import pytest
from freezegun import freeze_time

from core.utils import current_time


@freeze_time("2026-09-02 10:30:00")
def test_get_current_time_format_is_hh_mm():
    assert current_time.get_current_time() == "10:30"


@freeze_time("2026-09-02 23:59:59")
def test_get_current_time_at_late_hour():
    assert current_time.get_current_time() == "23:59"


@freeze_time("2026-09-02 10:30:00")
def test_get_current_date_format_is_iso():
    assert current_time.get_current_date() == "2026-09-02"


@freeze_time("2026-09-02 10:30:00")  # 2026-09-02 is a Wednesday
def test_get_current_weekday_returns_english_name():
    assert current_time.get_current_weekday() == "Wednesday"


def test_weekday_names_start_on_monday():
    assert len(current_time.WEEKDAY_NAMES) == 7
    for day in range(7, 14):  # 2026-09-07 is a Monday
        with freeze_time(f"2026-09-{day:02d} 10:30:00"):
            expected = datetime(2026, 9, day).strftime("%A")
            assert current_time.get_current_weekday() == expected


@freeze_time("2026-09-02 10:30:00")
def test_get_current_time_info_returns_four_tuple():
    info = current_time.get_current_time_info()
    assert isinstance(info, tuple)
    assert len(info) == 4
    time_str, date_str, weekday, lunar = info
    assert time_str == "10:30"
    assert date_str == "2026-09-02"
    assert weekday == "Wednesday"
    assert lunar == "Year of the Horse (2026), month 7, day 21"


@freeze_time("2026-09-02 10:30:00")
def test_get_current_lunar_date_is_in_english():
    lunar = current_time.get_current_lunar_date()
    assert lunar == "Year of the Horse (2026), month 7, day 21"


@freeze_time("2025-08-01 10:30:00")
def test_lunar_leap_month_is_named():
    assert (
        current_time.get_current_lunar_date()
        == "Year of the Snake (2025), leap month 6, day 8"
    )
