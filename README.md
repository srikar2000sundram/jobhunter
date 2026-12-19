# jobbot

**Give it your resume. It builds your profile from it and then does the job-hunting steps for you on
Naukri and LinkedIn, in a Chrome window you can watch.**

No AI service is needed. You can optionally plug in your own (see [Answer modes](#answer-modes)).
Everything runs on your computer. You sign in to the sites yourself; jobbot never sees your password.

> **Use at your own risk.** LinkedIn forbids automation and Naukri limits it. Keep the daily limits low and
> watch the window. The signed-in steps (Naukri chat, LinkedIn form, connect, message, headline refresh) were
> built from the live sites but need a **supervised first run** before you trust them.

---

## Contents
[What it does](#what-it-does) · [How it works](#how-it-works) · [Requirements](#requirements) · [Install](#install) ·
[Three ways to use it](#three-ways-to-use-it) · [First run](#first-run-step-by-step) · [Answer modes](#answer-modes) ·
[Profile refresh](#profile-refresh-twice-a-day) · [Configuration](#configuration) · [Project layout](#project-layout) ·
[Safety](#safety-and-privacy) · [Limits](#honest-limits) · [Troubleshooting](#troubleshooting) · [Documentation](#documentation)

---

## What it does

| Feature | What happens |
|---|---|
| **Resume first** | Titles, city, years and years-per-skill are read from your resume PDF. Anything you change is kept and marked "edited by you". A new or changed PDF is re-read automatically. |
| **Naukri apply** | Searches recent jobs, clicks Apply, answers recruiter chat questions only from facts you confirmed, skips the rest. |
| **LinkedIn Easy Apply** | Same for Easy Apply jobs. An unknown question discards the application instead of guessing. |
| **Connection requests** | Sends a short note (role, company, job ID) to the hiring people on relevant jobs. |
| **Follow-up messages** | Messages new HR / recruiter / manager connections with your resume attached. |
| **Company-site jobs list** | Jobs that only accept applications on the company's own site are saved with links, so you can apply yourself. |
| **Profile refresh** | Twice a day, swaps your Naukri headline between two approved versions so the profile shows as recently updated. |
| **Dry run** | Searches and lists what it would do. Applies and sends nothing. |
| **Answer modes** | *Rules only* (default) or *AI helper* (optional, your own key). |
| **Agent-ready** | Open the folder in Claude Code (or a similar agent) and say "set up jobbot". |

## How it works

```mermaid
flowchart LR
    R[Resume PDF] --> P[Profile<br/>from resume + your edits]
    P --> S[Search jobs<br/>titles x cities]
    S --> F{Relevant?<br/>blocked words, companies}
    F -- no --> L[Log: skip]
    F -- yes --> A[Apply in Chrome]
    A --> Q{Recruiter question?}
    Q -- yes --> E[Answer engine<br/>rules first, optional AI]
    E -- known --> A
    E -- unknown --> SK[Skip question]
    A --> L2[Log row with link<br/>daily counter, pause]
    A -- company site only --> T[Company-site list]
```
Rule of thumb: **it only states facts from your resume or that you confirmed; unknown means skip.**
Step by step: [docs/CODE_FLOW.md](docs/CODE_FLOW.md).

## Requirements

| Need | Notes |
|---|---|
| Python 3.11 or newer | [uv](https://docs.astral.sh/uv/) installs and manages it for you |
| [uv](https://docs.astral.sh/uv/) | project and package manager |
| Google Chrome | jobbot drives it (visible window). Optional: Edge via `JOBBOT_CHROME_CHANNEL=msedge` |
| Your own Naukri and/or LinkedIn account | you sign in yourself, once |
| Your resume as a **text PDF** | a scanned image has no text to read |
| Windows | tested on Windows only. Scheduling (profile refresh) uses Windows Task Scheduler |

## Install

```
git clone https://github.com/srikar2000sundram/jobhunter.git
cd jobhunter
uv sync          # creates .venv and installs the dependencies from pyproject.toml
```
Optional: copy `.env.example` to `.env` to change folders, port or add an AI key. Windows launchers: `start_ui.bat`, `start_terminal.bat`.

## Three ways to use it

| | Web page | Terminal menu | With an AI coding agent |
|---|---|---|---|
| Start | `uv run jobbot-ui` | `uv run jobbot` | open the folder in Claude Code and say "set up jobbot" |
| Best for | most people: forms, badges, live log | keyboard users | being guided step by step |
| How you give details | Profile tab | `setup` questions | the agent asks you in chat |
| Docs | [feature 12](docs/features/12-web-ui.md) | [feature 13](docs/features/13-terminal-menu.md) | [feature 11](docs/features/11-agent-integration.md), [CLAUDE.md](CLAUDE.md) |

All three drive the same engine and the same `data/profile.yaml`, so you can mix them.

## First run, step by step

1. **Resume.** Upload the PDF in the web page, or copy it to `data/resume/`. Check the roles, years and skills it shows.
2. **Profile.** Fill what a resume cannot tell: current and expected CTC, notice period, relocation cities. Fix any value that is wrong. Tick **My answers are true**, save.
3. **Sign in.** Run tab (or `login naukri` / `login linkedin`): a Chrome window opens, you sign in, you close it. One site is enough.
4. **Dry run.** Nothing is applied or sent. Open the **Run logs** and check the job titles and links.
5. **Small real run.** `limit=3`, watching the Chrome window. Then raise it if the results look right.
6. **Company-site jobs.** Open that tab to apply yourself to jobs that cannot be applied to on Naukri/LinkedIn.

Terminal equivalents: `scan`, `setup`, `login naukri`, `apply naukri dry`, `apply naukri limit=3`, `todo`, `report`.

## Answer modes

How screening questions (CTC, notice, "years of X", yes/no) are answered:

| | **Rules only** (default) | **AI helper** (optional) |
|---|---|---|
| Needs | nothing | your own AI account: key in `.env` **and** the switch turned on |
| Rules can answer | answered from your profile | same, rules always go first |
| Rules cannot answer | question skipped | asked to your AI service, reply checked, else skipped |
| Data leaves your computer | no | question text + skills/years/CTC/notice (never name, email, phone) |

`mode = ai` only if the key is set **and** the switch is on. Switch: Profile tab, or `mode ai` / `mode rules` / `mode test`
in the terminal, or `uv run jobbot-agent mode`. Full definition: [docs/features/10-ai-mode.md](docs/features/10-ai-mode.md).

## Profile refresh (twice a day)

Approve a "version B" headline in the Profile tab, then:
```
uv run jobbot-refresh schedule      # 08:30 sets B, 19:30 restores your original A (times in config/settings.yaml)
uv run jobbot-refresh status
uv run jobbot-refresh unschedule
```
A second person (own resume and sign-in): add `--name <label> --data-dir <dir> --browser-dir <dir>`.
Details: [docs/features/09-profile-refresh.md](docs/features/09-profile-refresh.md).

## Configuration

Nothing tunable is hard-coded. Where to change things:

| To change | Edit |
|---|---|
| Daily limits, pauses, search sizes, refresh times | `config/settings.yaml` |
| Connection note and message text | `config/templates.yaml` |
| Blocked words, question patterns, who gets messaged | `config/filters.yaml` |
| Skill list and resume-reading patterns | `config/skills.yaml` |
| Website addresses and button selectors (fix here if a site changes) | `config/sites.yaml` |
| Folders, port, browser, AI key | `.env` (copy `.env.example`; never commit it; no passwords) |

All options: [docs/features/14-configuration.md](docs/features/14-configuration.md).

## Project layout

```
pyproject.toml          uv project: dependencies and commands
CLAUDE.md, AGENTS.md    instructions for AI coding agents
.env.example            optional machine settings (copy to .env)
config/                 tunable settings and recruiter message text (plain yaml)
src/jobbot/
  core/                 resume_parser, profile_store, answers, ai, common (log, counters, pauses, browser)
  sites/                naukri, linkedin, connect, message, profile_refresh  (one file per website action)
  services/             tracker (company-site list)
  interfaces/           terminal, runner, refresh_cli, agent_cli, web/ (app.py + index.html)
  constants.py          fixed values
  prompts.py            every sentence jobbot shows or sends to an AI
  paths.py              every folder (set in .env)
data/                   YOUR private data: resume, profile.yaml, runs/ logs (git-ignored)
tests/                  offline tests with made-up data
docs/                   manual, code flow, architecture, one page per feature
```

Commands installed by `uv sync`: `jobbot`, `jobbot-ui`, `jobbot-run`, `jobbot-agent`, `jobbot-refresh`. Checks: `uv run pytest`.

## Safety and privacy

- Real applying is **locked** until you tick "My answers are true". Dry runs never apply or send.
- Never enters passwords, OTPs, PAN, Aadhaar, passport, bank details or date of birth.
- Unknown question: skipped (Naukri) or the application discarded (LinkedIn). It never guesses.
- Stops at Naukri's daily quota, LinkedIn's daily limit, pause message and weekly invitation limit. It never works around limits or captchas.
- Daily limits and random pauses between actions are on by default.
- **Your data stays on your computer** in `data/` and `.browser_profile/` (both git-ignored). In *Rules only* mode jobbot talks only to
  Naukri and LinkedIn, through the browser you can see. In *AI helper* mode, question text and the listed facts also go to **your** AI provider.

## Honest limits

- Tested on two resume layouts on Windows. A scanned or unusual PDF may read badly; you can fix any value in the Profile tab.
- Years per skill are a **minimum** counted from role dates. Raise one only if it is true.
- Some defaults (skill list, title suggestions) lean towards AI and Python roles. Edit `config/skills.yaml` for another field.
- If Naukri or LinkedIn change their pages, selectors in `config/sites.yaml` need updating.
- Free-text questions ("describe yourself") are skipped on purpose.
- AI mode is tested with a fake reply, not against live providers. Use **Test AI connection** first.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Missing config key" | a value was removed from `config/*.yaml`; the message names it |
| Signed out | run the sign-in step again |
| Port busy | set `JOBBOT_UI_PORT` in `.env` |
| `uv: command not found` | install uv, reopen the terminal |
| Real run refused | tick "My answers are true" in the Profile tab (or finish `setup`) |
| AI mode still says rules | key missing in `.env`, provider not `anthropic`/`openai`, or switch off. Run `mode` |
| A site stopped working | update its selector in `config/sites.yaml` |
| Crash after deleting `data/runs/` | do not delete it while the app runs; restart the app |

## Documentation

Start with [docs/README.md](docs/README.md).

- [docs/MANUAL.md](docs/MANUAL.md): beginner guide to the approach, tools and daily use
- [docs/CODE_FLOW.md](docs/CODE_FLOW.md): how the code flows end to end, with diagrams
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): more detailed diagrams
- [docs/features/](docs/features/): one page per feature (resume parsing, profile, answer engine, Naukri, LinkedIn, connect,
  messages, company-site list, profile refresh, answer modes, agent use, web UI, terminal, configuration, logs and safety)
- [CLAUDE.md](CLAUDE.md): instructions for AI coding agents that operate this repo
