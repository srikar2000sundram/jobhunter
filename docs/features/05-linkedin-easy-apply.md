# 05 LinkedIn Easy Apply

**Code:** `src/jobbot/sites/linkedin.py` · **Settings:** `config/sites.yaml > linkedin`, `config/settings.yaml > search`
**Run:** menu 5, `apply linkedin [dry] [limit=N]`

## What it does
Finds recent **Easy Apply** jobs through LinkedIn's public search, then fills the Easy Apply form
from the profile. Jobs that are not Easy Apply go to the company-site list.

## Flow
```
run()
  cap = daily limit - today's count (and --limit)
  open LinkedIn feed; sign-in page? -> stop
  search(prof)         requests -> guest search API: last 24 h, your experience level codes,
                       Easy Apply filter, titles x locations, N pages -> job ids, titles, companies
  search_other()       the same search without the Easy Apply filter; extras go to the company-site list
  for each job not seen before:
      blocked title / no matching keyword / blocked company -> "skip"
      apply_one():  already applied -> "already"; no Easy Apply button -> saved to the company-site list ("company-site");
                    "Easy Apply" button -> drive_form():
            repeat up to form_steps: read each field/dropdown/radio question ->
            Answers (feature 03) -> fill; click Next / Review / Submit
            unknown question -> close the dialog and DISCARD the application (never guess)
      results: submitted | already | company-site | skip | dry | LIMIT | PAUSED | error (and "unknown" if no confirmation)
      LIMIT or PAUSED (LinkedIn's own daily-limit message) -> stop, never worked around
```

## Notes
- The public search needs no login; applying does (saved browser session).
- Company names, titles and ids are logged with a job link in the run CSV.
- Years/CTC/notice come from the profile only; see feature 03.
