# jobbot

Drop in your resume. jobbot reads it, asks you a few questions, and then does the steps we did
by hand: apply on **Naukri** and **LinkedIn Easy Apply**, send **connection requests** to the
people hiring, and send a **follow-up message with your resume** to new connections. Jobs that
only accept applications on the company site are saved in a list so you can apply yourself.

It runs only on your computer, in a Chrome window you can watch. You sign in yourself.

> Use at your own risk. LinkedIn forbids automation and Naukri limits it. Keep the daily
> limits low. The signed-in steps (Naukri chat, LinkedIn form, connect, message) were built from
> the live sites on 2026-12-19 but need a supervised first run (see "First run").

**New here? Read [docs/MANUAL.md](docs/MANUAL.md)** (approach, tools, folder layout, how the code flows).
Diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Quick start (uv)

```
uv sync                 # create .venv and install dependencies (once)
uv run jobbot-ui        # web page: upload resume -> Profile -> Run
uv run jobbot           # or the terminal menu
uv run pytest           # checks
```
Your resume goes in `data/resume/` (or upload it in the web page). Private data lives in
`data/` and `.browser_profile/` (git-ignored). Optional machine settings: copy `.env.example` to `.env`.

## Where things are

- `config/` tunable settings and recruiter message text (no code)
- `src/jobbot/` code: `core/` logic, `sites/` one file per website action, `interfaces/` terminal + web
- `src/jobbot/constants.py`, `prompts.py`, `paths.py` fixed values, screen text, folders
- `tests/` offline tests with made-up data