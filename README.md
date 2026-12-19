# jobbot

Give jobbot your resume PDF. It reads it, builds your profile from it, and then does the
job-hunting steps for you in a Chrome window you can watch.

> **Use at your own risk.** LinkedIn forbids automation and Naukri limits it. Keep the daily
> limits low and watch the window. The signed-in steps (Naukri chat, LinkedIn form, connect,
> message, headline refresh) need a supervised first run before you trust them.

## What it does

| Feature | What happens |
|---|---|
| **Resume first** | Titles, city, years and years-per-skill are read from your resume. Anything you edit is kept and marked "edited by you"; a new or changed PDF is re-read automatically. |
| **Naukri apply** | Searches recent jobs, clicks Apply, answers recruiter chat questions only from facts you confirmed, skips the rest. |
| **LinkedIn Easy Apply** | Same idea for Easy Apply jobs. |
| **Connection requests** | Sends a short note to hiring people (HR, talent acquisition, managers) for relevant jobs. |
| **Follow-up messages** | Messages new connections with your resume. |
| **Company-site jobs list** | Jobs that only accept applications on the company's own site are saved with links so you can apply yourself. |
| **Profile refresh** | Twice a day, swaps your Naukri headline between two approved versions so the profile shows as recently updated. |
| **Two answer modes** | **Rules only** (default): no AI service, nothing leaves your computer. **AI helper** (optional): needs your own key in `.env` *and* the switch turned on; only questions the rules cannot answer go to your AI service, and only short checked answers are accepted. Switch with the UI, `mode ai` / `mode rules`, or `jobbot-agent mode`. See [docs/features/10-ai-mode.md](docs/features/10-ai-mode.md). |
| **Agent-ready** | Open the folder in Claude Code (or a similar agent) and say set up jobbot: it asks for your resume and missing details, then runs the steps safely. See CLAUDE.md. |
| **Dry run** | Searches and lists what it would do, without applying or sending anything. |

Safety built in: daily limits, pauses between actions, real applying locked until you tick
"my answers are true", never types passwords, PAN, Aadhaar or date of birth, never gets around a
site's limit or captcha. You always sign in yourself.

## Quick start (uv)

```
uv sync                 # create .venv and install dependencies (once)
uv run jobbot-ui        # web page: Resume -> Profile -> Run
uv run jobbot           # or the terminal menu
uv run pytest           # offline checks
uv run jobbot-agent status   # JSON status for an AI coding agent
```

Needs Google Chrome and [uv](https://docs.astral.sh/uv/). Windows launchers: `start_ui.bat`, `start_terminal.bat`.

**First run, in this order**
1. Upload your resume in the web page (or put the PDF in `data/resume/`).
2. **Profile** tab: check each value, fill CTC / notice / relocation, tick "My answers are true", save.
3. **Run** tab: sign in to the site you want (just one is fine), then do a **dry run**.
4. Check the **Run logs** tab, then a small real run (limit 3) while watching Chrome.

## Profile refresh (twice a day)

Set and approve your version B headline in the Profile tab, then:

```
uv run jobbot-refresh schedule      # morning sets B, evening restores your original A
uv run jobbot-refresh status
uv run jobbot-refresh unschedule
```
A second person uses their own folders: add `--name <label> --data-dir <dir> --browser-dir <dir>`.
Times are in `config/settings.yaml` under `refresh`. Details: manual section 12.

## Project layout

```
config/                 tunable settings and recruiter message text (plain yaml, no code)
src/jobbot/
  core/                 resume parser, profile memory, answer rules, shared helpers
  sites/                one file per website action (naukri, linkedin, connect, message, profile_refresh)
  services/             company-site to-do list
  interfaces/           terminal menu, background runner, refresh command, local web UI
  constants.py          fixed values
  prompts.py            every sentence jobbot shows
  paths.py              all folders (can be changed in .env)
data/                   YOUR private data: resume, profile, logs (git-ignored)
tests/                  offline tests with made-up data
docs/                   MANUAL.md (start here) and ARCHITECTURE.md (diagrams)
```

## Settings

- Behaviour (limits, pauses, search sizes, refresh times): `config/settings.yaml`
- Recruiter note and message text: `config/templates.yaml`
- Blocked words and question patterns: `config/filters.yaml`
- Skill list and resume patterns: `config/skills.yaml`
- Website addresses and selectors (fix here if a site changes): `config/sites.yaml`
- Machine settings (folders, port, browser): copy `.env.example` to `.env`. No passwords in it, ever.

## Documentation

Start with [docs/README.md](docs/README.md).

- [docs/MANUAL.md](docs/MANUAL.md): beginner guide to the approach, tools, folders and daily use
- [docs/CODE_FLOW.md](docs/CODE_FLOW.md): how the code flows end to end, with diagrams
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): more detailed diagrams
- [docs/features/](docs/features/): one page per feature (resume parsing, profile, answer engine, Naukri, LinkedIn,
  connect, messages, company-site list, profile refresh, AI mode, agent use, web UI, terminal, configuration, logs and safety)
- [CLAUDE.md](CLAUDE.md): instructions for AI coding agents that operate this repo

## Privacy

Everything personal stays on your computer in `data/` and `.browser_profile/`, both git-ignored.
jobbot sends nothing anywhere except to Naukri and LinkedIn, through the browser you can see.
