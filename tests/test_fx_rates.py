"""
FILE: tests/test_fx_rates.py

WHY THIS FILE EXISTS (plain English):
    Exchange rates touch every number in the group accounts. A single wrong
    rate (a negative one, or a budget rate that changes mid-year) would
    quietly distort revenue, costs and every variance report. These tests
    check the whole rate table: how many rows there are, that US dollars
    never move, that rates stay in believable ranges, and that each rate
    type follows its rule (for example, one fixed budget rate per year).

WHAT GOES IN:  the rate table built by shared/generate/gen_fx_rates.py
WHAT COMES OUT: a pass or fail result for each check (nothing is saved)

HOW TO RUN IT: in the terminal, type:  python -m pytest tests/test_fx_rates.py -v

WHERE IT FITS: Step 3.7 (tests for the FX rate table).
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)
"""

import pandas as pd
import pytest

from shared.config import settings as s
from shared.generate.gen_fx_rates import build_fx_rates

# Believable ranges (US dollars per one unit of currency). They are wider
# than anything the generator produces, so they only fail if something is
# badly wrong.
PLAUSIBLE_BANDS = {
    "GBP": (0.90, 1.80),
    "EUR": (0.85, 1.45),
    "SGD": (0.62, 0.88),
    "INR": (0.0100, 0.0150),
    "CAD": (0.62, 1.00),
}


@pytest.fixture(scope="module")
def fx():
    """Build the rate table once and share it with every test in this file."""
    return build_fx_rates()


def _series(fx, currency, rate_type):
    """Return the rates for one currency and rate type, in date order."""
    part = fx[(fx["from_currency"] == currency) & (fx["rate_type"] == rate_type)]
    return part.sort_values("rate_date").reset_index(drop=True)


def test_total_row_count(fx):
    assert len(fx) == 1194


def test_rows_per_rate_type(fx):
    counts = fx["rate_type"].value_counts().to_dict()
    assert counts == {"Budget": 432, "Average": 330, "Closing": 330, "Forecast": 102}


def test_six_currencies_with_equal_row_counts(fx):
    counts = fx["from_currency"].value_counts()
    assert sorted(counts.index) == ["CAD", "EUR", "GBP", "INR", "SGD", "USD"]
    assert (counts == 199).all()


def test_rate_keys_are_unique(fx):
    assert fx["rate_key"].is_unique


def test_all_rates_are_positive(fx):
    assert (fx["rate"] > 0).all()


def test_usd_is_always_one(fx):
    usd = fx[fx["from_currency"] == "USD"]
    assert (usd["rate"] == 1.0).all()


def test_rates_stay_in_plausible_bands(fx):
    for currency, (low, high) in PLAUSIBLE_BANDS.items():
        part = fx[(fx["from_currency"] == currency) & (fx["rate_type"].isin(["Closing", "Average"]))]
        assert part["rate"].between(low, high).all(), currency


def test_average_sits_between_previous_and_current_close(fx):
    tolerance = 0.000002
    for currency in s.LOCAL_CURRENCIES:
        close = _series(fx, currency, "Closing")["rate"].to_numpy()
        average = _series(fx, currency, "Average")["rate"].to_numpy()
        starting = {"GBP": 1.31, "EUR": 1.11, "SGD": 0.74, "INR": 0.0131, "CAD": 0.80}[currency]
        previous = [starting] + list(close[:-1])
        for prev, curr, avg in zip(previous, close, average):
            assert min(prev, curr) - tolerance <= avg <= max(prev, curr) + tolerance


def test_budget_rate_is_fixed_within_each_fiscal_year(fx):
    budget = fx[fx["rate_type"] == "Budget"]
    distinct = budget.groupby(["from_currency", "fiscal_year"])["rate"].nunique()
    assert (distinct == 1).all()


def test_budget_rate_equals_prior_march_closing(fx):
    for currency in s.LOCAL_CURRENCIES:
        close = _series(fx, currency, "Closing").set_index("period_key")["rate"]
        budget = _series(fx, currency, "Budget").set_index("period_key")["rate"]
        assert budget["FY2023-24-P01"] == close["FY2022-23-P12"]
        assert budget["FY2026-27-P01"] == close["FY2025-26-P12"]


def test_forecast_rate_is_last_actual_close_held_flat(fx):
    for currency in s.LOCAL_CURRENCIES:
        last_close = _series(fx, currency, "Closing")["rate"].iloc[-1]
        forecast = _series(fx, currency, "Forecast")["rate"]
        assert (forecast == last_close).all()


def test_actual_rate_types_stop_at_last_actual_month(fx):
    last_actual = pd.Timestamp(s.LAST_ACTUAL_MONTH) + pd.offsets.MonthEnd(0)
    actual_types = fx[fx["rate_type"].isin(["Average", "Closing"])]
    assert pd.to_datetime(actual_types["rate_date"]).max() == last_actual
    forecast = fx[fx["rate_type"] == "Forecast"]
    assert pd.to_datetime(forecast["rate_date"]).min() > last_actual


def test_same_seed_gives_identical_table():
    first = build_fx_rates()
    second = build_fx_rates()
    assert first.equals(second)