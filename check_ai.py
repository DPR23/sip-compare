"""Measures how often the AI answers correctly. Run it with: python check_ai.py

Each row of questions.csv names the fund and figure that a correct answer must contain.
Rows with no fund are questions the data cannot answer, so the AI should say so.
"""
import csv
import time

import ask_ai
import calc
import data

FUNDS = ["UTI Nifty 50 Index", "Parag Parikh Flexi Cap", "Nippon India Small Cap"]


def fixed_results():
    """The same funds and dates every time, so the correct answers never change."""
    db = data.connect()
    codes = data.list_funds(db)
    return {name: calc.summary(data.get_prices(db, codes[name])["2016":"2025"], 5000) for name in FUNDS}


def is_correct(answer, row, results):
    if ask_ai.made_up_numbers(answer, row["question"], results):
        return False
    if not row["fund"]:
        return ask_ai.NO_ANSWER in answer
    # "fell 38.4%" and "-38.4%" mean the same, so ignore the minus sign.
    return results[row["fund"]][row["figure"]].lstrip("-") in answer


def main():
    results = fixed_results()
    with open("questions.csv", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["answer"] = ask_ai.ask(row["question"], results)
        row["correct"] = is_correct(row["answer"], row, results)
        print("PASS" if row["correct"] else "FAIL", "|", row["question"], "|", row["answer"])
        time.sleep(4)  # stay under the free limit
    with open("ai_results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"\n{sum(r['correct'] for r in rows)} of {len(rows)} correct")


if __name__ == "__main__":
    main()
