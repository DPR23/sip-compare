"""Answers questions about the results. The AI explains the figures; it never works them out."""
import json
import os
import re

MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
NO_ANSWER = "The data here does not answer that."
RULES = f"""You explain mutual fund results to a beginner in India.
Use only the facts you are given. Copy figures exactly as written. Never calculate or guess a figure.
If the facts do not answer the question, reply with only this sentence: {NO_ANSWER}
Never tell the user what to buy or sell, and never predict the future.
Use plain words and at most 80 words."""


def ask(question, facts):
    from google import genai  # imported here because it is slow to load, and most visitors never ask

    client = genai.Client(http_options={"api_version": "v1beta"})  # reads the key from GEMINI_API_KEY
    reply = client.models.generate_content(
        model=MODEL,
        contents=f"Facts:\n{json.dumps(facts, ensure_ascii=False, indent=1)}\n\nQuestion: {question}",
        config={"system_instruction": RULES, "temperature": 0},
    )
    return (reply.text or "").strip()


def numbers_in(text):
    return set(re.findall(r"\d+(?:,\d+)*(?:\.\d+)?", text))


def made_up_numbers(answer, question, facts):
    """Numbers in the answer that are in neither the facts nor the question."""
    return numbers_in(answer) - numbers_in(json.dumps(facts, ensure_ascii=False)) - numbers_in(question)
