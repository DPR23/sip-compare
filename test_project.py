"""Run with: pytest"""
import csv

import pandas as pd
import pytest

import ask_ai
import calc
import check_ai
import data


def prices(values, start="2020-01-01", freq="D"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq=freq), dtype=float)


def test_xirr_matches_the_example_in_excels_help_page():
    dates = [pd.Timestamp(d) for d in ("2008-01-01", "2008-03-01", "2008-10-30", "2009-02-15", "2009-04-01")]
    assert calc.xirr(dates, [-10000, 2750, 4250, 3250, 2750]) == pytest.approx(0.373362535, abs=1e-6)


def test_sip_buys_on_the_next_trading_day():
    nav = prices([10, 10, 20, 20], start="2024-01-30")  # 30 Jan to 2 Feb
    nav = pd.concat([nav, prices([25, 25], start="2024-03-04")])  # nothing between 2 Feb and 4 Mar
    sip = calc.run_sip(nav, 100)
    assert list(sip["date"].dt.strftime("%d %b")) == ["30 Jan", "04 Mar"]
    assert list(sip["units"]) == [10, 4]


def test_worst_fall():
    assert calc.worst_fall(prices([100, 200, 150, 90, 300])) == pytest.approx(-0.55)


def test_rolling_returns_of_steady_growth():
    nav = prices([1.1 ** (day / 365) for day in range(365 * 4)])
    assert calc.rolling_returns(nav).min() == pytest.approx(0.10)


def sip_of(*buys):
    return pd.DataFrame([{"date": pd.Timestamp(d), "price": p, "units": u} for d, p, u in buys])


def test_tax_uses_both_rates_and_the_tax_free_amount():
    nav = pd.Series([100.0, 200.0], index=pd.to_datetime(["2022-01-01", "2025-06-30"]))
    sip = sip_of(("2022-01-01", 100, 3000), ("2025-01-01", 150, 100))
    # Long-term gain 3,00,000 less 1,25,000 at 12.5%, plus short-term gain 5,000 at 20%.
    assert calc.tax_if_sold(sip, nav) == pytest.approx(175000 * 0.125 + 5000 * 0.20)


def test_short_term_loss_reduces_long_term_gain():
    nav = pd.Series([100.0, 200.0], index=pd.to_datetime(["2022-01-01", "2025-06-30"]))
    sip = sip_of(("2022-01-01", 100, 3000), ("2025-01-01", 300, 100))
    assert calc.tax_if_sold(sip, nav) == pytest.approx((300000 - 10000 - 125000) * 0.125)


def test_units_bought_before_february_2018_use_the_january_2018_price():
    nav = pd.Series([100.0, 180.0, 300.0], index=pd.to_datetime(["2016-01-01", "2018-01-31", "2025-06-30"]))
    sip = sip_of(("2016-01-01", 100, 2000))
    assert calc.tax_if_sold(sip, nav) == pytest.approx((2000 * (300 - 180) - 125000) * 0.125)


def test_rupees_uses_indian_commas():
    assert [calc.rupees(n) for n in (0, 999, 1000, 1234567, -50000)] == ["₹0", "₹999", "₹1,000", "₹12,34,567", "-₹50,000"]


def test_saving_prices_twice_keeps_one_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DB_FILE", tmp_path / "test.db")
    db = data.connect()
    for _ in range(2):
        data.save(db, 1, "Fund", [{"date": "31-12-2025", "nav": "12.5"}, {"date": "30-12-2025", "nav": "0"}])
    saved = data.get_prices(db, 1)
    assert saved.to_dict() == {pd.Timestamp("2025-12-31"): 12.5}


def test_made_up_numbers_are_caught():
    facts = {"Fund": {"Value": "₹12,63,509", "Yearly return (XIRR)": "14.2%"}}
    assert ask_ai.made_up_numbers("It grew to ₹12,63,509, or 14.2% a year.", "?", facts) == set()
    assert ask_ai.made_up_numbers("It grew by about 15%.", "?", facts) == {"15"}


def test_every_question_points_to_a_real_figure():
    results = check_ai.fixed_results()
    with open("questions.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            assert not row["fund"] or row["figure"] in results[row["fund"]]
