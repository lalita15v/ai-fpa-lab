"""
FILE: shared/generate/gen_fx_rates.py

WHY THIS FILE EXISTS (plain English):
    Our six companies keep their books in different currencies (pounds,
    euros, Singapore dollars, rupees, Canadian dollars and US dollars). To
    show one group result in US dollars, every amount has to be converted,
    and the right exchange rate depends on the job:
      - Average rate  : converts income and costs (spread across the month)
      - Closing rate  : converts balances at month end (cash, debtors, loans)
      - Budget rate   : one fixed rate for a whole year, so budget and actual
                        can be compared without currency noise
      - Forecast rate : our assumption for months that have not happened yet
    This script builds a table of all four, month by month. The rates are
    SYNTHETIC: they follow believable ranges and drift, but they are not
    real market data.

WHAT GOES IN:  the fiscal calendar (from gen_fiscal_calendar.py) and the
               seed and currency list from shared/config/settings.py
WHAT COMES OUT: data/master/fx_rates.csv (1,194 rows)

HOW TO RUN IT: from the project folder, type:
    python -m shared.generate.gen_fx_rates

HOW TO READ A RATE: every rate means "US dollars for ONE unit of the
    currency". So USD amount = local amount x rate. A GBP rate of 1.30
    means one pound is worth 1.30 dollars.

WHERE IT FITS: Step 3.6 (master data). Used to translate every ledger line
    to USD and to split variances into "real" and "currency" effects.
PROJECT: ai-fpa-lab (AI-assisted, human-in-the-loop FP&A platform)

NOTE: all data in this project is synthetic. No real company is represented.
"""

import numpy as np
import pandas as pd

from shared.config import settings as s
from shared.generate.gen_fiscal_calendar import build_fiscal_calendar

# Starting rate = the closing rate on 31 March 2022, just before our history
# begins. Volatility and drift are per year. These are invented but plausible.
CURRENCY_PARAMS = {
    "GBP": {"start": 1.31, "annual_vol": 0.07, "annual_drift": -0.010},
    "EUR": {"start": 1.11, "annual_vol": 0.06, "annual_drift": -0.005},
    "SGD": {"start": 0.74, "annual_vol": 0.03, "annual_drift": 0.000},
    "INR": {"start": 0.0131, "annual_vol": 0.03, "annual_drift": -0.025},
    "CAD": {"start": 0.80, "annual_vol": 0.05, "annual_drift": -0.010},
}

MEAN_REVERSION = 0.05   # how strongly a rate is pulled back towards its trend
RATE_DECIMALS = 6
SCENARIO = "Base"
SOURCE = "Synthetic"


def simulate_closing_rates(n_months: int, rng: np.random.Generator) -> dict:
    """Make a month-end closing rate for each currency over n_months months.

    Each month the rate moves by a random shock, and is gently pulled back
    towards a slow trend, so it wanders realistically without running away.
    """
    closes = {}
    for currency, p in CURRENCY_PARAMS.items():
        monthly_vol = p["annual_vol"] / np.sqrt(12)
        log_start = np.log(p["start"])
        log_rate = log_start
        shocks = rng.standard_normal(n_months)
        path = []
        for t in range(1, n_months + 1):
            log_trend = log_start + p["annual_drift"] * t / 12
            log_rate = log_rate + MEAN_REVERSION * (log_trend - log_rate) + monthly_vol * shocks[t - 1]
            path.append(np.exp(log_rate))
        closes[currency] = np.round(path, RATE_DECIMALS)
    return closes


def build_fx_rates() -> pd.DataFrame:
    """Build the full FX rate table and return it as a DataFrame."""
    cal = build_fiscal_calendar().reset_index(drop=True)
    is_actual = (cal["data_status"] == "Actual").to_numpy()
    n_actual = int(is_actual.sum())

    closes = simulate_closing_rates(n_actual, np.random.default_rng(s.SEED))
    # US dollars never move against themselves.
    closes[s.GROUP_CURRENCY] = np.ones(n_actual)
    starts = {c: p["start"] for c, p in CURRENCY_PARAMS.items()}
    starts[s.GROUP_CURRENCY] = 1.0

    rows = []

    def add(month, currency, rate_type, rate):
        rows.append(
            {
                "period_key": month["period_key"],
                "rate_date": month["month_end"],
                "fiscal_year": month["fiscal_year"],
                "fiscal_period": month["fiscal_period"],
                "from_currency": currency,
                "to_currency": s.GROUP_CURRENCY,
                "rate_type": rate_type,
                "rate": round(float(rate), RATE_DECIMALS),
                "scenario": SCENARIO,
                "source": SOURCE,
            }
        )

    for currency, close in closes.items():
        last_actual_close = close[-1]
        # "reference" closing rate for every month: the real one for actual
        # months, and the last actual closing rate held flat after that.
        reference = np.concatenate([close, np.full(len(cal) - n_actual, last_actual_close)])
        first_budget_year = cal.loc[0, "fiscal_year"]

        # Budget rate: fixed for a whole fiscal year, set from the closing
        # rate of the month just before the year starts.
        budget_by_year = {}
        for year, group in cal.groupby("fiscal_year", sort=False):
            first_index = group.index[0]
            if year == first_budget_year:
                budget_by_year[year] = starts[currency]
            else:
                budget_by_year[year] = reference[first_index - 1]

        previous_close = starts[currency]
        for index, month in cal.iterrows():
            add(month, currency, "Budget", budget_by_year[month["fiscal_year"]])
            if is_actual[index]:
                this_close = close[index]
                add(month, currency, "Closing", this_close)
                add(month, currency, "Average", (previous_close + this_close) / 2)
                previous_close = this_close
            else:
                add(month, currency, "Forecast", last_actual_close)

    table = pd.DataFrame(rows)
    table["rate_key"] = (
        table["from_currency"] + "-" + table["to_currency"] + "|"
        + table["rate_type"] + "|" + table["period_key"]
    )
    table = table.sort_values(["rate_type", "from_currency", "rate_date"]).reset_index(drop=True)
    return table


def main() -> None:
    """Build the FX table and save it as a CSV file."""
    s.MASTER_DIR.mkdir(parents=True, exist_ok=True)
    fx = build_fx_rates()
    output_path = s.MASTER_DIR / "fx_rates.csv"
    fx.to_csv(output_path, index=False)
    print(f"Wrote {len(fx)} rows to {output_path}")


if __name__ == "__main__":
    main()