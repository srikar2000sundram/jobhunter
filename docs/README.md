# jobbot documentation

| Start here | |
|---|---|
| [MANUAL.md](MANUAL.md) | Beginner guide: what it is, approach, tools, folders, setup, daily use |
| [CODE_FLOW.md](CODE_FLOW.md) | How the code flows end to end, with diagrams |
| [ARCHITECTURE.md](ARCHITECTURE.md) | More detailed diagrams |

## One page per feature (what it does, how it works, where the code is)

| # | Feature | Code |
|---|---|---|
| 01 | [Resume parsing](features/01-resume-parsing.md) | `core/resume_parser.py` |
| 02 | [Profile and "resume first, your edits win"](features/02-profile-and-provenance.md) | `core/profile_store.py` |
| 03 | [Answer engine](features/03-answer-engine.md) | `core/answers.py` |
| 04 | [Naukri apply](features/04-naukri-apply.md) | `sites/naukri.py` |
| 05 | [LinkedIn Easy Apply](features/05-linkedin-easy-apply.md) | `sites/linkedin.py` |
| 06 | [Connection requests](features/06-connection-requests.md) | `sites/connect.py` |
| 07 | [Follow-up messages](features/07-follow-up-messages.md) | `sites/message.py` |
| 08 | [Company-site jobs list](features/08-company-site-tracker.md) | `services/tracker.py` |
| 09 | [Profile refresh (headline, twice a day)](features/09-profile-refresh.md) | `sites/profile_refresh.py`, `interfaces/refresh_cli.py` |
| 10 | [Rules mode and optional AI mode](features/10-ai-mode.md) | `core/ai.py` |
| 11 | [Use with an AI coding agent](features/11-agent-integration.md) | `interfaces/agent_cli.py`, `CLAUDE.md` |
| 12 | [Web UI](features/12-web-ui.md) | `interfaces/web/` |
| 13 | [Terminal menu](features/13-terminal-menu.md) | `interfaces/terminal.py`, `runner.py` |
| 14 | [Configuration: where every value lives](features/14-configuration.md) | `config/`, `.env`, `paths.py`, `constants.py`, `prompts.py` |
| 15 | [Run logs, limits and safety](features/15-logs-limits-safety.md) | `core/common.py` |

Paths are relative to `src/jobbot/`.
