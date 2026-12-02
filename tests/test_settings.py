"""
FILE: tests/test_settings.py

WHY THIS FILE EXISTS (plain English):
    This file checks that the date helpers in shared/config/settings.py give
    the right answers. Fiscal calendars are easy to get wrong by one month,
    especially around 31 March and 1 April, and a wrong month would quietly
    corrupt every report built later. These tests catch that immediately.

WHAT GOES IN:  the settings and helper functions from shared/config/settings.py
WHAT COMES OUT: a pass or fail result for each check (nothing is saved)

HOW TO RUN IT: in the terminal, type:  python -m pytest tests/test_settings.py -v

WHERE IT FITS: Step 3.3 (first automated tests).
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)
"""

from datetime import date

import pytest

from shared.config import settings as s


def _month_starts(start, end):
    """List the first day of every month from start to end, inclusive."""
    months = []
    year, month = start.year, start.month
    while date(year, month, 1) <= end:
        months.append(date(year, month, 1))
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return months


@pytest.mark.parametrize(
    "d, expected_label, expected_period",
    [
        (date(2022, 4, 1), "FY2022-23", 1),     # very first day of history
        (date(2025, 3, 31), "FY2024-25", 12),   # last day of a fiscal year
        (date(2025, 4, 1), "FY2025-26", 1),     # first day of the next year
        (date(2026, 10, 31), "FY2026-27", 7),   # last closed actual month
        (date(2027, 3, 31), "FY2026-27", 12),   # end of the current year
        (date(2028, 3, 31), "FY2027-28", 12),   # end of the next budget year
    ],
)
def test_fiscal_label_and_period(d, expected_label, expected_period):
    assert s.fiscal_year_label(d) == expected_label
    assert s.fiscal_period(d) == expected_period


def test_periods_run_one_to_twelve_in_order():
    months = _month_starts(date(2026, 4, 1), date(2027, 3, 1))
    assert [s.fiscal_period(d) for d in months] == list(range(1, 13))


def test_history_covers_48_months():
    months = _month_starts(s.HISTORY_START, date(2026, 3, 1))
    assert len(months) == 48


def test_current_year_actuals_cover_7_months():
    months = _month_starts(date(2026, 4, 1), s.LAST_ACTUAL_MONTH)
    assert len(months) == 7


def test_fiscal_year_labels_across_history():
    months = _month_starts(s.HISTORY_START, s.LAST_ACTUAL_MONTH)
    labels = sorted({s.fiscal_year_label(d) for d in months})
    assert labels == [
        "FY2022-23", "FY2023-24", "FY2024-25", "FY2025-26", "FY2026-27",
    ]