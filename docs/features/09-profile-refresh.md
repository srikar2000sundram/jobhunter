# 09 Profile refresh (Naukri headline, twice a day)

**Code:** `src/jobbot/sites/profile_refresh.py`, `interfaces/refresh_cli.py` · **Settings:** `config/settings.yaml > refresh`, `config/sites.yaml > naukri_profile`
**Tests:** `tests/test_refresh.py`

## What it does
Naukri shows recently updated profiles to recruiters. jobbot swaps the resume headline between two versions:
- **B** (morning, 08:30): the headline the person approved (`profile.refresh.headline_b`).
- **A** (evening, 19:30): the original headline, saved to `data/headline_a.txt` on the first swap.

## Logic (`decide()`, pure and tested)
| Situation | Result |
|---|---|
| First ever swap | live headline becomes A |
| Live headline is A or B | normal swap |
| Live headline is neither (edited by hand) | the edit becomes the new A (old A is not lost silently) |
| Live headline equals B and A unknown | stop with a clear message |

## Flow
```
refresh_cli run [a|b]   (default by time of day, times from settings)
  profile has approved headline_b?  no -> stop
  open profile page; the person's name must be on the page (else wrong account -> nothing changed)
  edit headline -> decide() -> fill -> Save -> reload -> check the new text is on the page -> log
```
Log: `data/refresh.log`.

## Scheduling
`jobbot-refresh schedule | status | unschedule` use Windows Task Scheduler (task names start with
`JobbotRefresh`). A second person adds `--name --data-dir --browser-dir` so profile, backup and sign-in stay separate.

## Safety
Edits only the headline; needs the person's approval of B; never types a password; any failure is logged and changes nothing else.
