# 10 Answer modes: Rules only, or AI helper

**Code:** `src/jobbot/core/ai.py` (status, switch, test, helper), hook in `core/answers.py`
**Text/prompts:** `prompts.py` (`AI_SYSTEM`, `AI_USER`, `MODE_*`) · **Settings:** `config/settings.yaml > ai`, `.env`
**Tests:** `tests/test_ai.py`, `tests/test_mode.py`

## 1. Definitions

| Term | Meaning |
|---|---|
| **Mode** | How screening questions are answered during a run. Exactly one of two values: `rules` or `ai` |
| **Rules mode** | Only jobbot's built-in rules ([feature 03](03-answer-engine.md)). No AI service is contacted. Default |
| **AI mode** | Rules first. If the rules cannot answer a question, jobbot asks **your own** AI service, then checks the reply |
| **Key** | Your AI account details in `.env`: `JOBBOT_AI_PROVIDER`, `JOBBOT_AI_MODEL`, `JOBBOT_AI_API_KEY` (and `JOBBOT_AI_BASE_URL` for an OpenAI-compatible server). This is the *ability* to use AI |
| **Switch** | Your *choice*, saved in your profile (`ai.enabled`). Off by default. This is the *permission* to use AI |
| **Screening question** | A question a recruiter chat or application form asks (CTC, notice, years of X, yes/no) |

**The mode is derived, never stored on its own:** `mode = ai` only if the **key** is set **and** the **switch** is on.

| Key in `.env` | Switch | Resulting mode |
|---|---|---|
| no | off | **rules** (default) |
| no | on | **rules** (switch is remembered; AI starts when a key is added) |
| yes | off | **rules** (key present but you did not allow AI) |
| yes | on | **ai** |

## 2. What AI does, and what it never does

**Does:** answers one screening question the rules could not answer, as `Yes`, `No`, a short number, or one exact option from a list.

**Never:** choose or rank jobs, write messages or connection notes, change your profile, answer PAN / Aadhaar / date of birth / passwords / bank details, or receive your name, email, phone or company names. These are fixed in code (`prompts.py > AI_NEVER`), not settings.

## 3. How to switch (any of four ways)

| Where | Command / action |
|---|---|
| **Web UI** | Profile tab -> *Answer mode* -> click **Rules only** or **AI helper** -> **Save profile**. The card shows the current mode, why, and whether a key is set |
| **Terminal** | `mode` (show) · `mode ai` · `mode rules` · `mode test` |
| **Agent tool** | `uv run jobbot-agent mode` · `mode rules` · `mode ai --user-confirmed` · `mode test` (switching to AI needs the flag because data then leaves the computer) |
| **File** | `data/profile.yaml`: `ai: {enabled: true}` (prefer the other ways) |

To add the key, copy `.env.example` to `.env` and fill the four `JOBBOT_AI_*` lines. `.env` is git-ignored. **Never commit it.**

## 4. How to check which mode is active

- Start of every apply run prints: `Answer mode: rules only ...` or `Answer mode: AI helper ON (provider) ...`.
- In AI mode, each AI-answered question prints `[ai] question -> answer` in the live output.
- `mode` (terminal) or `jobbot-agent mode` shows `mode`, `switch_on`, `key_configured`, `provider`, `model`, `reason`.
- **Test the connection** (UI button, `mode test`, `jobbot-agent mode test`): sends one harmless message ("Reply with exactly one word: Yes") with **no profile facts** to confirm the key, provider and model work.

## 5. What happens to one question (AI mode)

```
Answers.for_text / for_choice
  1. never-answer list (PAN, DOB, password...)?  -> SKIP. AI is not called
  2. your own rules, CTC, notice, years, relocation, city, hands-on skill  -> answer. AI is not called
  3. rules gave up -> Helper.answer():
        build facts      total years, role titles + dates, years per skill, skills, CTC, notice, city,
                         relocation cities, your own rules      (no name / email / phone / companies)
        send             system rules + facts + question (+ options) to your provider
        validate reply   accept only: Yes | No | number up to 12 characters | exactly one listed option
                         "SKIP", long text, anything else  -> SKIP
        print            [ai] question -> answer
```
The system rules tell the AI: use only the facts, never assume, reply SKIP when unsure, reply with the answer only.
The same question in one run is asked once (cached).

## 6. Failure behaviour

| Problem | Result |
|---|---|
| Wrong key, no internet, quota used up, timeout (30 s) | the question is **skipped**, the run continues |
| AI replies with a sentence | skipped |
| Provider name not `anthropic` or `openai` | key counts as "not set", rules mode |
| Switch on, no key | rules mode; the start line says so |

## 7. Privacy and cost

- **Rules mode sends nothing anywhere.**
- AI mode sends, to the provider *you* chose, the question text and the facts listed above. Your provider's terms and prices apply.
- The key is read from `.env`, never printed, never written to logs or the profile.

## 8. Providers

- `anthropic`: Anthropic Messages API.
- `openai`: OpenAI Chat Completions format; also works with any compatible server by setting `JOBBOT_AI_BASE_URL`.
- Model names are whatever your account offers; jobbot does not guess one.
- Not verified against live services in this repo's tests (tests use a fake reply). Use **Test connection** first.

## 9. Common questions

- *Can I use AI mode without the switch?* No. Both key and switch are needed, on purpose.
- *Does AI mode replace the "my answers are true" lock?* No. Real applying still needs it.
- *Is an AI answer ever a fact about me?* Only if the facts you gave support it; otherwise it must SKIP. You can still read every `[ai]` line afterwards.
- *Different from the agent feature?* Yes. [Feature 11](11-agent-integration.md) lets a coding agent operate jobbot; this page is about answering questions during a run.
