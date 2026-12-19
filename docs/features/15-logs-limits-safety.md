# 15 Run logs, daily limits and safety

**Code:** `src/jobbot/core/common.py` · **Files:** `data/runs/*.csv`, `data/runs/state.json`

## Run log (`RunLog`)
One CSV per run: `time, site, job_id, title, result, note, link`. Every job or person gets a row with a link.
`summary()` prints counts per result at the end of a run. The UI Run logs tab and `report` read these files.

## Counters (`state.json`)
- `applied_today(site, kind)` and `bump()` count today's applies, requests and messages.
- `seen_ids()` and `mark_seen()` remember jobs and people already handled so they are never repeated.
- Per-day limits: `limit_for(profile, key)` = the person's own limit, else the default in `config/settings.yaml`.

## Pacing
`pause()` waits a random time between actions (default 6 to 14 s); `settle()` waits for a page to load.
Values are in `config/settings.yaml > pacing`.

## Filters
`title_blocked`, `title_relevant`, `company_blocked` decide which jobs are skipped before anything is clicked.

## Browser
`launch()` opens a real, visible Chrome with a saved sign-in folder (`.browser_profile/`). The person signs in themselves.

## Safety rules built in
- Real applying is locked until the person confirms "my answers are true"; dry runs do nothing.
- Never enters passwords, OTPs, PAN, Aadhaar, passport, bank details or date of birth.
- Unknown question: skip (Naukri) or discard the application (LinkedIn).
- Stops at Naukri's quota, LinkedIn's daily limit, pause message or weekly invitation limit; never works around them or captchas.
- Everything personal stays in `data/` and `.browser_profile/` (git-ignored).
- Do not delete `data/runs/` while the app runs.
