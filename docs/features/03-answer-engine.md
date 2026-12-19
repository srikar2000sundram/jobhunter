# 03 Answer engine (screening questions)

**Code:** `src/jobbot/core/answers.py` · **Settings:** `config/filters.yaml` (`question_patterns`, `never_answer_pattern`, `city_words`)
**Tests:** `tests/test_answers.py` (14 cases)

## What it does
Decides how to answer a recruiter question on Naukri chat or a LinkedIn form: a text/number, a
Yes/No, or one option out of a list. **Unknown means skip, never guess.**

## Decision order (first match wins)
```
question text
 1. never-answer list?  PAN, Aadhaar, passport, date of birth, password, OTP, bank, IFSC...  -> SKIP
 2. your own rules      profile > answers > rules (pattern -> answer), e.g. "face.to.face" -> No
 3. CTC                 expected or current; "lakh" units -> LPA number, otherwise rupees
 4. notice period       days from the profile (for options: smallest option >= your notice)
 5. years               "total experience" or the longest matching skill in answers.skill_years
 6. yes/no              relocation (Yes only if every city named is one you accept)
                        "do you live in X" (compares current city)
                        "hands-on with X" (Yes only if X is a skill found in the resume)
 7. nothing matched     SKIP
        (optional, AI mode only: ask the person's own AI service, see feature 10)
```

## Functions
- `core(question)` returns `"Yes" | "No" | number text | None`
- `for_text(question)` free-text box · `for_choice(question, options)` returns the exact option text to click

## Rules to remember
- Only facts from the profile are used. A skill with no years entered gets skipped.
- The never-answer list is checked before everything, including AI mode.
- Patterns live in YAML so a new phrasing can be added without code.
