# 12 Web UI

**Code:** `src/jobbot/interfaces/web/app.py` (FastAPI), `index.html` (one page, plain JavaScript)
**Start:** `uv run jobbot-ui` or `start_ui.bat` · **Address:** `http://127.0.0.1:8791` (port in `config/settings.yaml`, or `JOBBOT_UI_PORT`)

Listens on this computer only (127.0.0.1).

## Tabs
| Tab | Shows / does |
|---|---|
| Resume | upload or re-read a PDF; parsed name, years, roles timeline, skills |
| Profile | every value with a badge (from resume / edited by you / your input / needs you), skill-years table, answer rules, answer mode (AI), headline refresh, limits, "My answers are true", Save |
| Run | sign in buttons, dry runs, small real runs, headline buttons, live output, Stop |
| Company-site jobs | list with links and a status dropdown |
| Run logs | each run's CSV with results and links |

## API (used by the page)
| Endpoint | Purpose |
|---|---|
| `GET /api/state` | profile, missing fields, running job, live log, mode line (also re-reads a changed resume) |
| `POST /api/profile` | save edits (sections preferences, answers, limits, connect, refresh, ai); records what changed |
| `POST /api/reset` | reset one field to the resume value |
| `POST /api/upload`, `/api/scan` | save and read a PDF (PDF only, size limit, safe file name) |
| `POST /api/run` | start `login <site>`, `refresh a\|b`, or `apply ...` (only commands matching a fixed pattern) |
| `POST /api/ai/test` | one harmless message to check the AI key (no profile facts sent) |
| `POST /api/stop` | stop the running process (only the one the UI started) |
| `GET /api/todo`, `POST /api/todo/{site}/{id}/{status}` | company-site list |
| `GET /api/runs`, `/api/runs/{name}` | run logs |

## How a run starts
The server launches `python -m jobbot.interfaces.runner <command>` as a separate process, streams its output to the Run tab,
and allows one run at a time. Real runs are refused until "My answers are true" is saved.
