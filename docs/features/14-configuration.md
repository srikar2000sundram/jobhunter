# 14 Configuration: where every value lives

**Code:** `src/jobbot/config.py` (`cfg("file.key.path")`), `paths.py`, `constants.py`, `prompts.py`

Nothing tunable is hard-coded. A missing key stops with a clear message that names the key and file.

| Kind of value | Where | Example |
|---|---|---|
| Machine settings (folders, port, browser, AI key) | `.env` (copy `.env.example`; git-ignored; no passwords) | `JOBBOT_DATA_DIR`, `JOBBOT_UI_PORT`, `JOBBOT_AI_API_KEY` |
| AI answer switch | profile (`ai.enabled`): Profile tab, `mode ai/rules`, or `jobbot-agent mode` | on/off, per person |
| Behaviour numbers | `config/settings.yaml` | daily limits, pauses, search sizes, refresh times, AI timeout |
| Skill list, resume patterns | `config/skills.yaml` | skills, aliases, title suggestions, date patterns |
| Blocked words, question patterns, who to message | `config/filters.yaml` | never-answer list, city words, `message_people` |
| Text sent to recruiters | `config/templates.yaml` | connection note, messages |
| Website addresses and selectors | `config/sites.yaml` | buttons, URLs, wording |
| Fixed values in code | `constants.py` | site names, CSV columns, safe patterns |
| Text shown to the person | `prompts.py` | menu, questions, AI instructions |
| All folders and files | `paths.py` | `data/`, `data/resume/`, `data/runs/`, `.browser_profile/` |

## Per-person vs shared
Per person (in `data/`): profile, resume, logs, counters. Shared (in `config/`): behaviour and site wording.
A second person on the same computer sets their own `JOBBOT_DATA_DIR` and `JOBBOT_BROWSER_DIR`.

## Load order for folders
Real environment variables > `.env` > defaults in `paths.py`.
