# jobbot manual (for beginners)

This manual explains **what jobbot is, why it is built this way, which tools it uses, and how
the code flows**. No prior knowledge is assumed. Read it from top to bottom once.

---

## 1. What problem does jobbot solve?

Applying for jobs by hand is repetitive: search, open a job, click Apply, answer the same
questions again and again. jobbot does these repeated steps for you, on **Naukri** and
**LinkedIn**, in a real Chrome window that you can watch.

The one big idea: **your resume is the single source of truth.**
jobbot reads your resume PDF and fills in everything it can (job titles, city, years of
experience, years per skill). You may change any value. jobbot remembers what *you* changed
and never overwrites it when the resume is read again.

---

## 2. The approach, in plain words

1. **Read the resume** (PDF -> text -> facts such as roles, dates, skills).
2. **Build a profile** (`data/profile.yaml`). Each value is tagged: *from resume*, *edited by you*, or *needs you*
   (things a resume cannot know, like expected salary).
3. **You sign in yourself** in a Chrome window. jobbot never sees or stores your password.
   Chrome keeps the session in `.browser_profile/`.
4. **Search and act**: for each site jobbot searches jobs that match the profile, then applies,
   sends connection requests, or sends messages. It answers recruiter questions **only from
   facts you confirmed**. If it does not know an answer, it **skips**, never guesses.
5. **Log everything** to `data/runs/` (a CSV file with links). Jobs that only accept applications
   on the company website go to a to-do list so you can apply yourself.

Safety rules built in: daily limits, pauses between actions, a "my answers are true" lock before
real applying, dry runs that do nothing, and it never types passwords, PAN or date of birth.

---

## 3. Technologies used (and why)

| Tool | What it is | Why we use it |
|---|---|---|
| **Python 3.11+** | The programming language | Easy to read, great libraries |
| **uv** | Python project and package manager | One command creates the environment and runs the app |
| **Playwright** | Controls a real browser by code | Click and type on Naukri/LinkedIn like a person |
| **pypdf** | Reads PDF text | To read your resume |
| **PyYAML** | Reads `.yaml` settings files | Settings that a person can edit, no code needed |
| **requests** | Simple web calls | LinkedIn's public job search |
| **FastAPI + uvicorn** | A small web server | Powers the local web page (UI) |
| **HTML + JavaScript** | One page, no framework | The UI in your browser, nothing to install |
| **pytest** | Test runner | Checks the logic still works after changes |
| **cmd** (built into Python) | Simple text menu | The terminal version |

---

## 4. Folder structure

```
jobbot/
├─ pyproject.toml          uv project file: name, dependencies, commands
├─ .env / .env.example     optional machine settings (folders, port). No passwords!
├─ README.md               quick start
├─ config/                 SETTINGS a person may tune (plain yaml, no code)
│   ├─ settings.yaml         limits, pauses, search sizes, UI port
│   ├─ skills.yaml           skill list, resume-reading patterns
│   ├─ filters.yaml          blocked words, question patterns
│   ├─ templates.yaml        connection note + message text sent to recruiters
│   └─ sites.yaml            website addresses and button selectors
├─ src/jobbot/             THE CODE
│   ├─ paths.py              every folder/file location (reads .env)
│   ├─ config.py             loads config/*.yaml  -> cfg("settings.x.y")
│   ├─ constants.py          fixed values (site names, CSV columns, safe patterns)
│   ├─ prompts.py            every sentence jobbot shows or asks
│   ├─ core/                 logic with NO website code
│   │   ├─ resume_parser.py    PDF -> roles, skills, years
│   │   ├─ profile_store.py    "from resume / edited by you" memory
│   │   ├─ answers.py          decides how to answer recruiter questions
│   │   └─ common.py           run log, daily counters, pauses, browser launch
│   ├─ sites/                ONE FILE PER WEBSITE ACTION
│   │   ├─ naukri.py           search + apply on Naukri
│   │   ├─ linkedin.py         search + Easy Apply on LinkedIn
│   │   ├─ connect.py          connection requests to hiring people
│   │   └─ message.py          follow-up messages with resume
│   ├─ services/tracker.py   company-site-only to-do list
│   └─ interfaces/           HOW A PERSON USES IT
│       ├─ terminal.py         text menu
│       ├─ runner.py           background runner (the web UI starts this)
│       └─ web/app.py + index.html   local web UI
├─ data/                   YOUR PRIVATE DATA (git-ignored)
│   ├─ resume/               drop your PDF here
│   ├─ profile.yaml          your profile
│   └─ runs/                 logs, counters, company_site_jobs.csv
├─ tests/                  automatic checks (use made-up people only)
└─ docs/                   MANUAL.md (this), ARCHITECTURE.md (diagrams)
```

### Design principles we followed

- **Single responsibility**: each file does one job (parsing, answering, one website action).
- **Open for extension**: to support a new site, add one file in `sites/`; nothing else changes.
- **Depend on small, clear pieces**: `sites/*` use `core/*`; `core/*` never import `sites/*`.
- **No hard-coded values**: tunable numbers/text live in `config/*.yaml`; fixed words in
  `constants.py`; screen text in `prompts.py`; folders in `paths.py`/`.env`. A missing
  setting stops with a clear message instead of using a hidden default.
- **Privacy**: everything personal lives in `data/` and `.browser_profile/`, both git-ignored.

---

## 5. How the code flows

### 5.1 Start-up
```
you run:  uv run jobbot-ui     (or  uv run jobbot)
   -> paths.py reads .env and finds the folders
   -> profile_store.ensure_fresh():
        newest PDF in data/resume/ has a new hash?  yes -> re-read it, keep your edits
```

### 5.2 Reading the resume (`core/resume_parser.py`)
```
PDF --pypdf--> text lines
  -> parse_roles(): a line with a date range ("Jul 2021 - Present") starts a job;
                    lines with university/degree words are education, not jobs
  -> months per job  -> years per skill (skill mentioned in a job's text counts that job's months)
  -> build_profile(): titles, city, years, skills -> profile dictionary
```
Years per skill are a **minimum** (counted from dates). Raise a number only if it is true.

### 5.3 "Resume first, your edits win" (`core/profile_store.py`)
`profile.yaml` has a `meta` block:
- `baseline`: what the resume said last time
- `edited`: fields where your value differs from the baseline

On every re-scan: fields **not** edited are refreshed from the resume; **edited** fields are kept.
"Reset to resume" in the UI puts one field back to the baseline.

### 5.4 One apply run
```
terminal.py / runner.py   "apply naukri limit=3"
   -> checks: profile exists, "answers reviewed" ticked (unless dry run)
   -> common.launch(): opens Chrome with saved sign-in
   -> sites/naukri.run(ctx, profile):
        build search URLs from your titles + locations
        for each job:  skip blocked titles/companies/seen jobs
                       click Apply
                       if a question chat appears -> answers.Answers decides:
                            never-answer list? -> skip
                            your own rule? -> that answer
                            CTC / notice / years / yes-no -> from profile
                            unknown -> skip the question
                       write one row to the run log
        stop at the daily limit
   -> log.summary() printed
```
Company-site-only jobs call `services/tracker.add()` and appear in the **Company-site jobs** tab.

### 5.5 The web UI
```
browser page (index.html, plain JavaScript)
   <-- JSON -->  FastAPI (interfaces/web/app.py)
      /api/state   profile + status + live log
      /api/upload  save PDF and read it
      /api/profile save your edits (profile_store marks what you changed)
      /api/run     start `jobbot.interfaces.runner` as a separate process, stream its output
```
The server only listens on your own computer (127.0.0.1).

---

## 6. Setup (once)

1. Install **Google Chrome** and **uv** (https://docs.astral.sh/uv/).
2. In the project folder:
   ```
   uv sync
   ```
   This creates `.venv` and installs the dependencies listed in `pyproject.toml`.
3. Optional: copy `.env.example` to `.env` to change folders or the port.

## 7. Daily use

```
uv run jobbot-ui        # web page (recommended)
uv run jobbot           # terminal menu
uv run pytest           # run the checks
```
Without uv you can still run: `set PYTHONPATH=src` then `python -m jobbot`.

Recommended first run: upload resume -> check **Profile** -> tick "My answers are true" ->
**Run**: sign in -> dry run -> small real run (limit 3) while watching Chrome.

## 8. Changing things (no code needed)

| I want to... | Edit |
|---|---|
| change daily limits, pauses | `config/settings.yaml` |
| change the connection note / message text | `config/templates.yaml` |
| block more job-title words | Profile tab, or `config/filters.yaml` |
| add skills jobbot should recognise | `config/skills.yaml` |
| move my data folder | `.env` -> `JOBBOT_DATA_DIR` |
| fix a site if its buttons change | `config/sites.yaml` |

## 9. Add a new website (for developers)

1. Create `src/jobbot/sites/<site>.py` with `run(ctx, prof, limit=None, dry=False)` returning a `RunLog`.
2. Add its addresses to `config/sites.yaml` and its name to `constants.py`.
3. Add it to the `mods` map in `interfaces/terminal.py`.
4. Add a test in `tests/`.

## 10. Troubleshooting

- **"Missing config key"**: a setting was removed from `config/*.yaml`; the message names it.
- **Sign-in lost**: run the Sign in step again.
- **Port busy**: set `JOBBOT_UI_PORT` in `.env`.
- **A site changed its page**: update the selector in `config/sites.yaml`.
- **Do not delete `data/runs/` while the app is running.**

## 11. Honest limits

LinkedIn forbids automation and Naukri limits it; keep limits low and watch the window.
Reading years per skill from dates is a minimum, not a fact. The signed-in steps need a
supervised first run before you trust them.

---

## 12. Profile refresh (Naukri headline, twice a day)

Naukri shows recruiters profiles that were updated recently. jobbot swaps your resume headline
between two versions so the profile counts as updated:

- **Version B** (morning, 08:30): the headline you approve in the Profile tab.
- **Version A** (evening, 19:30): your original headline, saved automatically in `data/headline_a.txt`
  the first time it runs. If you edit the headline by hand, jobbot adopts your edit as the new A.

Times are in `config/settings.yaml` under `refresh`. It only edits the headline, never applies to jobs.

**Set up**
1. Profile tab -> "Profile refresh": check the suggested headline (built only from the resume),
   edit it until every word is true, tick **approve**, **Save profile**. Without approval it refuses to run.
2. Run tab -> sign in to Naukri once, then try **Set version B** and **Restore version A**.
3. Schedule it (creates two Windows tasks):
   ```
   uv run jobbot-refresh schedule
   uv run jobbot-refresh status        # check
   uv run jobbot-refresh unschedule    # remove
   ```
4. A second person (e.g. a brother with his own resume and Naukri login) uses a separate data and
   browser folder:
   ```
   uv run jobbot-refresh schedule --name brother --data-dir D:\jobbot-brother\data --browser-dir D:\jobbot-brother\browser
   ```
   Sign in once with the same folders set in `.env` (`JOBBOT_DATA_DIR`, `JOBBOT_BROWSER_DIR`).

Results are written to `data/refresh.log`. Tasks run only while the computer is on and you are signed in to Windows.
---

## 13. Two modes: rules only, or with your own AI service

| | **Rules mode** (default) | **AI mode** (optional) |
|---|---|---|
| Needs | nothing | your own AI account and key |
| Questions the rules can answer (CTC, notice, years, relocation, your own rules) | answered from your profile | same, rules still go first |
| Questions the rules cannot answer | skipped | asked to your AI service, then checked |
| Cost / data sent | none | each unanswered question + your skills, years, CTC, notice (never name, email, phone) goes to your provider |

AI mode is only used when **both** are true: a key is set in .env, and "Use my AI helper" is ticked in the Profile tab.
Each run prints which mode it is in. In AI mode, every AI answer is printed in the live output as [ai] question -> answer.

**Set up AI mode**
1. In .env set JOBBOT_AI_PROVIDER (nthropic or openai; openai also fits any OpenAI-compatible server via
   JOBBOT_AI_BASE_URL), JOBBOT_AI_MODEL (a model name your account offers) and JOBBOT_AI_API_KEY.
   Never commit .env (it is git-ignored).
2. Profile tab -> Answer mode -> tick **Use my AI helper** -> Save.

**Guards that stay on in AI mode**
- PAN, Aadhaar, date of birth, passwords, bank details are never sent and never answered.
- The AI is told to use only the facts and reply SKIP when unsure.
- A reply is accepted only if it is Yes, No, a short number, or exactly one of the listed options. Anything else is a skip.
- A network or key error is a skip, not a crash.
- Real applying still needs "My answers are true". AI answers are not a substitute for checking your facts.

The AI helps only with screening questions. It does not choose jobs, write messages or change your profile.
---

## 14. Using jobbot with an AI coding agent (Claude Code or similar)

Open this folder in the agent and say, for example, "set up jobbot for me". The agent reads
CLAUDE.md (also AGENTS.md, and a ready-made subagent in .claude/agents/) and then:

1. asks you to copy your resume PDF into data/resume/,
2. reads it and shows what it found,
3. asks only for what is missing (CTC, notice, cities...) and saves your answers,
4. reads the facts back and waits for your plain "yes" before confirming them,
5. tells you to sign in yourself, does a dry run, and only runs the real steps in small batches when you ask.

It talks to jobbot through uv run jobbot-agent status|scan|set|confirm, which prints JSON, and
uv run jobbot-run apply .... The agent follows the same hard rules as jobbot: no passwords or IDs,
no invented facts, no getting around site limits. confirm refuses to run without --user-confirmed.
This is separate from AI mode (section 13): the agent helps you operate jobbot; AI mode answers screening
questions during a run. You can use either, both, or neither.