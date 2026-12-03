"""
FILE: tests/test_fiscal_calendar.py

WHY THIS FILE EXISTS (plain English):
    The fiscal calendar is the backbone of the project: every report joins
    to it to find the year, period and quarter of a month. If one row is
    wrong (for example, a month labelled with the wrong quarter), every
    report built later is quietly wrong too. These tests check the whole
    calendar, row by row, so mistakes are caught at once.

WHAT GOES IN:  the calendar table built by shared/generate/gen_fiscal_calendar.py
WHAT COMES OUT: a pass or fail result for each check (nothing is saved)

HOW TO RUN IT: in the terminal, type:  python -m pytest tests/test_fiscal_calendar.py -v

WHERE IT FITS: Step 3.5 (tests for the fiscal calendar).
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)
"""

from datetime import date

import pandas as pd
import pytest

from shared.generate.gen_fiscal_calendar import build_fiscal_calendar


@pytest.fixture(scope="module")
def cal():
    """Build the calendar once and share it with every test in this file."""
    return build_fiscal_calendar()


def test_has_72_months(cal):
    assert len(cal) == 72


def test_period_keys_are_unique(cal):
    assert cal["period_key"].is_unique


def test_first_and_last_period(cal):
    assert cal.iloc[0]["period_key"] == "FY2022-23-P01"
    assert cal.iloc[-1]["period_key"] == "FY2027-28-P12"


def test_every_fiscal_year_has_12_months(cal):
    counts = cal.groupby("fiscal_year").size()
    assert len(counts) == 6
    assert (counts == 12).all()


def test_january_to_march_is_q4(cal):
    jan_to_mar = cal[cal["calendar_month"].isin([1, 2, 3])]
    assert len(jan_to_mar) == 18
    assert (jan_to_mar["fiscal_quarter"] == "Q4").all()
    assert (jan_to_mar["fiscal_half"] == "H2").all()


def test_leap_year_february(cal):
    feb_2024 = cal[cal["month_start"] == date(2024, 2, 1)].iloc[0]
    feb_2025 = cal[cal["month_start"] == date(2025, 2, 1)].iloc[0]
    assert feb_2024["days_in_month"] == 29
    assert feb_2025["days_in_month"] == 28


def test_status_counts(cal):
    counts = cal["data_status"].value_counts().to_dict()
    assert counts == {"Actual": 55, "Forecast": 5, "Future": 12}


def test_status_never_goes_backwards(cal):
    order = {"Actual": 0, "Forecast": 1, "Future": 2}
    assert cal["data_status"].map(order).is_monotonic_increasing


def test_year_end_flag_is_march_only(cal):
    year_ends = cal[cal["is_year_end"]]
    assert len(year_ends) == 6
    assert (year_ends["calendar_month"] == 3).all()


def test_no_gaps_between_months(cal):
    starts = pd.to_datetime(cal["month_start"])
    ends = pd.to_datetime(cal["month_end"])
    gaps = (starts.shift(-1) - ends).dropna()
    assert (gaps == pd.Timedelta(days=1)).all()