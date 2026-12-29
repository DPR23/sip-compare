"""The maths. Every function takes prices and returns numbers, so it is easy to test."""
import pandas as pd

# Tax rules for equity funds, tax year 2026-27. Check these every year.
SHORT_TERM_RATE = 0.20       # sold within 12 months of buying
LONG_TERM_RATE = 0.125       # sold after more than 12 months
TAX_FREE_LONG_TERM = 125000  # long-term gain that is tax-free each year
OLD_UNITS_DATE = pd.Timestamp("2018-01-31")


def run_sip(nav, monthly):
    """Invest a fixed amount every month, on the first trading day on or after the due date."""
    due_dates = pd.date_range(nav.index[0], nav.index[-1], freq=pd.DateOffset(months=1))
    rows = nav.index.searchsorted(due_dates)
    bought = nav.iloc[rows]
    return pd.DataFrame({"date": bought.index, "price": bought.values, "units": monthly / bought.values})


def value_over_time(sip, nav):
    """What the SIP was worth on each day."""
    units = sip.set_index("date")["units"].cumsum()
    return units.reindex(nav.index).ffill() * nav


def xirr(dates, amounts):
    """Yearly return when money goes in on different dates.

    Finds the rate at which all payments, brought back to the first date, add up to zero.
    Money you pay in is negative, money you get back is positive.
    """
    years = [(d - dates[0]).days / 365 for d in dates]
    low, high = -0.99, 10.0
    for _ in range(100):  # halve the range until it closes in on the answer
        rate = (low + high) / 2
        total = sum(a / (1 + rate) ** y for a, y in zip(amounts, years))
        if total > 0:
            low = rate
        else:
            high = rate
    return rate


def worst_fall(nav):
    """The biggest drop from a peak to a later low."""
    return (nav / nav.cummax() - 1).min()


def rolling_returns(nav, years=3):
    """Yearly return for every possible period of this length, not just one lucky period."""
    daily = nav.resample("D").ffill()
    growth = daily / daily.shift(365 * years)
    return (growth ** (1 / years) - 1).dropna()


def tax_if_sold(sip, nav):
    """Estimated tax if every unit of an equity fund is sold on the last day.

    Leaves out the 4% cess, any surcharge and the fund's exit load.
    """
    sell_date, sell_price = nav.index[-1], nav.iloc[-1]
    cost = sip["price"].copy()

    # Units bought before February 2018 may use the price on 31 January 2018 as their cost.
    if nav.index[0] <= OLD_UNITS_DATE < sell_date:
        old_price = min(nav.asof(OLD_UNITS_DATE), sell_price)
        old = sip["date"] <= OLD_UNITS_DATE
        cost[old] = cost[old].clip(lower=old_price)

    gain = sip["units"] * (sell_price - cost)
    is_long = sip["date"] < sell_date - pd.DateOffset(years=1)
    long_gain, short_gain = gain[is_long].sum(), gain[~is_long].sum()

    if short_gain < 0:  # a short-term loss reduces the long-term gain, but not the other way round
        long_gain, short_gain = long_gain + short_gain, 0
    return short_gain * SHORT_TERM_RATE + max(long_gain - TAX_FREE_LONG_TERM, 0) * LONG_TERM_RATE


def rupees(amount):
    """Indian commas: 1234567 becomes ₹12,34,567."""
    text = str(round(abs(amount)))
    head, tail = text[:-3], text[-3:]
    while head:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    return ("-" if round(amount) < 0 else "") + "₹" + tail


def summary(nav, monthly):
    """Every figure for one fund, as text ready to show or to give to the AI."""
    sip = run_sip(nav, monthly)
    invested, value = monthly * len(sip), value_over_time(sip, nav).iloc[-1]
    yearly = xirr([*sip["date"], nav.index[-1]], [-monthly] * len(sip) + [value])
    result = {
        "Invested": rupees(invested),
        "Value": rupees(value),
        "Gain": rupees(value - invested),
        "Yearly return (XIRR)": f"{yearly:.1%}",
        "Worst fall": f"{worst_fall(nav):.1%}",
        "Tax if sold": rupees(tax_if_sold(sip, nav)),
    }
    rolling = rolling_returns(nav)
    if len(rolling):
        result["Worst 3-year return"] = f"{rolling.min():.1%}"
        result["Typical 3-year return"] = f"{rolling.median():.1%}"
        result["Best 3-year return"] = f"{rolling.max():.1%}"
    return result
