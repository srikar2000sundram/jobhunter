# 06 Connection requests (LinkedIn)

**Code:** `src/jobbot/sites/connect.py` · **Wording:** `config/templates.yaml > connect_note` · **Run:** menu 7, `apply connect [dry] [limit=N]`

## What it does
For relevant jobs, finds the people in "Meet the hiring team" and sends each a connection request
with a short note naming the role, company and job ID.

## Flow
```
run()
  cap = connection_requests_per_day - sent today
  LinkedIn search (feature 05) -> relevant jobs only (title filter, blocked companies)
  for up to connect_max_jobs_per_run jobs:
      open job -> read the hiring-team cards (HIRING_JS)
      for up to connect_people_per_job people not contacted before:
          build_note()    template filled with your title, the role, company, job id, a few skills;
                          longer than your note limit (200 free / 300 Premium)? skip that person
          connect_to()    open their profile -> Connect (or More > Connect) -> Add a note -> Send
                          pending / already connected / no Connect button -> "skip"; weekly invitation limit -> "LIMIT"
                          results: sent | skip | failed | unknown | dry | LIMIT
          save_contact()  remember who was asked and for which job (the message step uses it)
      LIMIT -> stop, never worked around
```

## Notes
- The note length limit is a profile value (Profile tab). Notes that do not fit are skipped, not cut.
- Dry run builds the notes and lists people without sending.
