import pytest

from jobbot.core.answers import Answers

CASES = [
    ("What is your expected CTC (in LPA)?", None, "24"),
    ("Current CTC in rupees", None, "1500000"),
    ("Notice period (days)?", None, "15"),
    ("How many years of experience do you have in Python?", None, "3"),
    ("How many years of experience in Java?", None, None),          # unknown -> skip, never guess
    ("Total years of experience", None, "3"),
    ("Are you willing to relocate to Pune?", None, "Yes"),
    ("Are you willing to relocate to Chennai?", None, None),
    ("Do you currently live in Noida?", None, "Yes"),
    ("Are you comfortable with face to face interview?", None, "No"),   # your own rule
    ("Enter your PAN number", None, None),                              # never answered
    ("Do you have hands-on experience with LangGraph?", None, "Yes"),
    ("Notice period", ["Immediate", "15 days or less", "1 month"], "15 days or less"),
    ("Do you have experience with LangChain?", ["Yes", "No"], "Yes"),
]


@pytest.mark.parametrize("question,options,want", CASES)
def test_answer(prof, question, options, want):
    a = Answers(prof)
    got = a.for_choice(question, options) if options else a.for_text(question)
    assert got == want
