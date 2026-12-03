"""
FILE: shared/generate/gen_fiscal_calendar.py

WHY THIS FILE EXISTS (plain English):
    Reports need to say things like "this is period 7 of FY2026-27, in
    quarter 3, and it is a closed actual month". This script builds a
    calendar table, one row per month, that answers those questions. Every
    other data table will look up its dates here, so the whole project
    agrees on what "Q4" or "FY27" means (for us, Q4 is January to March).

WHAT GOES IN:  dates and fiscal-year rules from shared/config/settings.py
WHAT COMES OUT: data/master/fiscal_calendar.csv (72 rows, Apr 2022 to Mar 2028)

HOW TO RUN IT: from the project folder, type:
    python -m shared.generate.gen_fiscal_calendar

WHERE IT FITS: Step 3.4 (master data). Used by almost every later script.
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)

NOTE: all data in this project is synthetic. No real company is represented.
"""

import calendar
from datetime import date

import pandas as pd

from shared.config import settings as s


def month_status(first_day: date) -> str:
    """Say whether a month is a closed actual, a forecast month or in the future."""
    if first_day <= s.LAST_ACTUAL_MONTH:
        return "Actual"
    if s.fiscal_year_label(first_day) == s.fiscal_year_label(s.LAST_ACTUAL_MONTH):
        return "Forecast"
    return "Future"


def build_fiscal_calendar() -> pd.DataFrame:
    """Build the monthly calendar table and return it as a DataFrame."""
    rows = []
    year, month = s.HISTORY_START.year, s.HISTORY_START.month

    while date(year, month, 1) <= s.CALENDAR_END:
        first_day = date(year, month, 1)
        days_in_month = calendar.monthrange(year, month)[1]
        last_day = date(year, month, days_in_month)

        period = s.fiscal_period(first_day)
        fiscal_year = s.fiscal_year_label(first_day)

        rows.append(
            {
                "period_key": f"{fiscal_year}-P{period:02d}",
                "month_start": first_day,
                "month_end": last_day,
                "calendar_year": year,
                "calendar_month": month,
                "month_name": calendar.month_abbr[month],
                "days_in_month": days_in_month,
                "fiscal_year": fiscal_year,
                "fiscal_year_short": f"FY{str(s.fiscal_year_end(first_day))[2:]}",
                "fiscal_period": period,
                "fiscal_quarter": f"Q{(period - 1) // 3 + 1}",
                "fiscal_half": "H1" if period <= 6 else "H2",
                "is_year_end": period == 12,
                "data_status": month_status(first_day),
            }
        )

        month += 1
        if month == 13:
            year, month = year + 1, 1

    return pd.DataFrame(rows)


def main() -> None:
    """Build the calendar and save it as a CSV file."""
    s.MASTER_DIR.mkdir(parents=True, exist_ok=True)
    calendar_table = build_fiscal_calendar()
    output_path = s.MASTER_DIR / "fiscal_calendar.csv"
    calendar_table.to_csv(output_path, index=False)
    print(f"Wrote {len(calendar_table)} rows to {output_path}")


if __name__ == "__main__":
    main()