# 10 Two modes: rules only, or with your own AI service

**Code:** `src/jobbot/core/ai.py`, hook in `core/answers.py` · **Prompts:** `prompts.py` (`AI_SYSTEM`, `AI_USER`) · **Settings:** `config/settings.yaml > ai`, `.env`
**Tests:** `tests/test_ai.py`

## Modes
- **Rules mode (default):** no AI service, nothing extra needed.
- **AI mode (optional):** on only when **both** a key is in `.env` (`JOBBOT_AI_PROVIDER`, `JOBBOT_AI_MODEL`, `JOBBOT_AI_API_KEY`)
  **and** "Use my AI helper" is ticked in the Profile tab. Either missing = rules mode.

## What the AI does
Only one job: a screening question the rules (feature 03) could not answer.
```
Answers.for_text / for_choice
   rules answered?  -> use it (AI never overrides rules)
   never-answer pattern? -> SKIP, AI not called
   AI on? -> Helper.answer(question, options):
        facts_text(profile)   total years, role titles + dates, years per skill, skills, CTC, notice, city,
                              relocation cities, your own rules. NO name, email, phone, company names
        _call()               Anthropic Messages API, or an OpenAI-compatible /chat/completions, with `requests`
        validate(reply)       accepted: Yes, No, a short number, or exactly one of the listed options
                              anything else (including SKIP, long text, errors) -> skip the question
        prints "[ai] question -> answer" in the run output
```

## Guarantees
- The key is read from `.env` and never printed or logged.
- Network or key errors are a skip, never a crash.
- Same question in one run is asked once (cached).
- The AI does not choose jobs, write messages or edit the profile.

## Privacy
In AI mode the question text and the facts above are sent to the person's own provider. Rules mode sends nothing anywhere.
