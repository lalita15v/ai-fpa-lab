"""
FILE: shared/config/settings.py

WHY THIS FILE EXISTS (plain English):
    Every script in this project needs the same basic facts: when the
    financial year starts, which months are actuals, which currencies we
    use, and where files are saved. Instead of typing these in many places
    (and risking a mismatch), we keep them here, in one control panel.
    It also holds three small helpers that turn any date into a fiscal
    year label such as "FY2026-27" and a fiscal period such as 7.

WHAT GOES IN:  nothing (it only defines values and small functions)
WHAT COMES OUT: constants and helpers that other scripts import

WHERE IT FITS: Step 3.2 (shared settings). Every generator script uses it.
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)

NOTE: all data in this project is synthetic. No real company is represented.
"""

from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Folder locations (worked out from where this file sits, so the project can
# live on any drive without edits)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
MASTER_DIR = DATA_DIR / "master"
TRANSACTION_DIR = DATA_DIR / "transactions"

# ---------------------------------------------------------------------------
# Randomness: a fixed seed means anyone running the scripts gets identical
# synthetic data every time.
# ---------------------------------------------------------------------------
SEED = 42

# ---------------------------------------------------------------------------
# Fiscal calendar: the year runs 1 April to 31 March and is named by the
# year it ends in (so April 2026 to March 2027 is FY2026-27).
# ---------------------------------------------------------------------------
FISCAL_YEAR_START_MONTH = 4
HISTORY_START = date(2022, 4, 1)         # first day of historical data
LAST_ACTUAL_MONTH = date(2026, 10, 1)    # October 2026 is the last closed month
CALENDAR_END = date(2028, 3, 31)         # end of FY2027-28, prepared for next budget
CURRENT_FORECAST_VERSION = "Fcst 7+5 Oct-26"

# ---------------------------------------------------------------------------
# Currencies
# ---------------------------------------------------------------------------
GROUP_CURRENCY = "USD"
LOCAL_CURRENCIES = ["GBP", "EUR", "SGD", "INR", "CAD"]


def fiscal_year_end(d: date) -> int:
    """Return the calendar year in which the fiscal year of date d ends."""
    return d.year + 1 if d.month >= FISCAL_YEAR_START_MONTH else d.year


def fiscal_year_label(d: date) -> str:
    """Return the fiscal year label for date d, for example 'FY2026-27'."""
    end_year = fiscal_year_end(d)
    return f"FY{end_year - 1}-{str(end_year)[2:]}"


def fiscal_period(d: date) -> int:
    """Return the fiscal period number (1 to 12) for date d. April is 1."""
    return ((d.month - FISCAL_YEAR_START_MONTH) % 12) + 1
