# 13 Terminal menu

**Code:** `src/jobbot/interfaces/terminal.py` (Python `cmd`), `interfaces/runner.py` · **Text:** `prompts.py`
**Start:** `uv run jobbot` or `start_terminal.bat`

## Menu numbers
`1` scan resume · `2` setup questions · `3` sign in · `4` Naukri · `5` LinkedIn · `6` both · `7` connect · `8` message · `9` dry run (both, connect, message) · `0` exit

## Commands
| Command | Does |
|---|---|
| `scan` | reads the resume, keeps your edits, prints roles and skills |
| `setup` | asks titles, city, locations, years, CTC, notice, relocation, note title, blocked words, years per skill, then "answers true?" |
| `login naukri\|linkedin` | opens Chrome; sign in yourself; press Enter |
| `apply naukri\|linkedin\|both\|connect\|message [dry] [limit=N]` | runs the steps; prints the answer mode first |
| `todo`, `todo open N`, `todo done N`, `todo skip N`, `todo all` | company-site jobs |
| `mode`, `mode rules`, `mode ai`, `mode test` | show or switch the answer mode (rules only / AI helper), or test the AI key. See [feature 10](10-ai-mode.md) |
| `profile` | prints the profile and what is missing |
| `report` | latest run log (last 25 rows) |
| `menu`, `exit` | |

## Rules
- Real `apply` is blocked until `answers.reviewed` is true (set at the end of `setup`). Dry runs are always allowed.
- On start the terminal re-reads a new or changed resume automatically.
- `runner.py` is the same engine without prompts; the web UI and agents call it.
