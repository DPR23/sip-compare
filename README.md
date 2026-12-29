# SIP Compare

Shows what a monthly investment (SIP) in Indian mutual funds would have become, and answers questions about the result in plain words.

**Live demo:** https://sip-compare.onrender.com (free hosting, so the first visit can take up to a minute)

![The app](screenshot.png)

## What it does

- Compares up to three funds over the same dates.
- Shows the yearly return (XIRR), worst fall, estimated tax, and the worst, typical and best 3-year return.
- Answers questions with Gemini, using only the figures in the table.
- Comes with seven funds from 2013 to December 2026, and can add any fund from [mfapi.in](https://www.mfapi.in).

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Questions need a free [Gemini API key](https://aistudio.google.com/apikey) in the `GEMINI_API_KEY` environment variable. Everything else works without it. Run the tests with `pytest`.

## How it works

| File | What it does |
| --- | --- |
| `calc.py` | The maths: SIP, XIRR, worst fall, rolling returns, tax |
| `data.py` | Keeps prices in SQLite and downloads new ones |
| `ask_ai.py` | Sends the figures and the question to Gemini |
| `check_ai.py` | Scores the AI on the questions in `questions.csv` |
| `app.py` | The web page |

**Why XIRR?** Each SIP instalment is invested for a different length of time. Treating them all as invested on day one gives the wrong yearly return.

**Keeping the AI honest.** The AI never calculates. It gets finished figures and is told to copy them or say the data does not answer the question. The app then warns the user if an answer has a number that is not in the table. `python check_ai.py` asks 20 questions, five of which the data cannot answer, and counts the correct replies.

## Limits

- The tax figure is an estimate for equity funds at tax year 2026-27 rates. It leaves out cess, surcharge and exit loads. Check the current rules before relying on it.
- The AI check looks for the right figure in the answer. It does not judge how clear the explanation is.
- Past returns do not predict future returns. This is not investment advice.

## Credits

Included prices come from [historical-mf-data](https://github.com/captn3m0/historical-mf-data) (MIT licence), which collects them from AMFI. New prices come from mfapi.in.
