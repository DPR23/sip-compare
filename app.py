"""The web page. Run it with: streamlit run app.py"""
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ask_ai
import calc
import data

COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]

st.set_page_config(page_title="SIP Compare", layout="wide")
st.title("SIP Compare")
st.write("See what a monthly investment in Indian mutual funds would have become, and how rough the ride was.")

db = data.connect()
funds = data.list_funds(db)
names = list(funds)

# --- Choices ---
left, middle, right = st.columns([3, 1, 1])
defaults = [n for n in ("UTI Nifty 50 Index", "Parag Parikh Flexi Cap") if n in funds]
chosen = left.multiselect("Funds (up to 3)", names, default=defaults, max_selections=3)
monthly = middle.number_input("Monthly amount (₹)", min_value=100, value=5000, step=500)
start_year = right.selectbox("Start year", range(2013, pd.Timestamp.now().year), index=3)

with st.expander("Update prices or add a fund"):
    code = st.number_input("Fund code from mfapi.in (leave at 0 to update the chosen funds)", min_value=0, step=1)
    if st.button("Download prices"):
        try:
            for fund_code in [code] if code else [funds[n] for n in chosen]:
                data.download(db, fund_code)
            st.rerun()
        except Exception as error:
            st.error(f"Could not download prices: {error}")

if not chosen:
    st.info("Choose at least one fund.")
    st.stop()

# --- Compare every fund over the same dates, so the comparison is fair ---
prices = {name: data.get_prices(db, funds[name]) for name in chosen}
start = max([pd.Timestamp(start_year, 1, 1)] + [p.index[0] for p in prices.values()])
end = min(p.index[-1] for p in prices.values())
if end - start < pd.Timedelta(days=365):
    st.warning("These funds share less than one year of prices. Choose an earlier year or other funds.")
    st.stop()
prices = {name: p[start:end] for name, p in prices.items()}
results = {name: calc.summary(p, monthly) for name, p in prices.items()}

st.subheader(f"₹{monthly:,} a month from {start:%d %b %Y} to {end:%d %b %Y}")
st.dataframe(pd.DataFrame(results).T, width="stretch")

chart = go.Figure()
for name, p in prices.items():
    value = calc.value_over_time(calc.run_sip(p, monthly), p)
    colour = COLOURS[names.index(name) % len(COLOURS)]  # a fund keeps its colour when others change
    chart.add_scatter(
        x=value.index, y=value / 100000, name=name, line=dict(color=colour, width=2), hovertemplate="₹%{y:.2f} lakh"
    )
chart.update_layout(
    title="Value of your investment", hovermode="x unified", showlegend=True, yaxis_title="₹ lakh",
    legend=dict(orientation="h", y=1.08), margin=dict(t=90),
)
st.plotly_chart(chart, width="stretch")

# --- Questions ---
st.subheader("Ask about these results")
question = st.text_input("Your question", placeholder="Which fund had the smaller fall?", max_chars=200)
if question and not os.getenv("GEMINI_API_KEY"):
    st.info("Questions are not switched on here yet. They need a Gemini API key in GEMINI_API_KEY.")
elif question:
    try:
        answer = ask_ai.ask(question, results)
        st.write(answer)
        if ask_ai.made_up_numbers(answer, question, results):
            st.warning("This answer has a number that is not in the table above. Trust the table.")
    except Exception as error:
        st.error(f"The AI could not answer: {error}")

st.caption(
    "Past returns do not predict future returns, and this is not investment advice. The tax figure is an estimate for "
    "equity funds at tax year 2026-27 rates, if everything were sold on the last day. It leaves out cess, surcharge "
    "and exit loads."
)
