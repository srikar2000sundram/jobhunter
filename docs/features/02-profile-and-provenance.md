# 02 Profile and "resume first, your edits win"

**Code:** `src/jobbot/core/profile_store.py`, `core/common.py` (load/save) · **File:** `data/profile.yaml`

## What it does
Keeps one profile per person, built from the resume, and remembers which values the person changed.

## Profile sections
| Section | Holds |
|---|---|
| `candidate` | facts read from the resume (name, years, roles, skills). Rebuilt on every scan |
| `preferences` | titles, locations, current city, CTC, notice, relocation cities, blocked words/companies |
| `answers` | total years, years per skill, your own answer rules, `reviewed` (the "my answers are true" lock) |
| `connect` | your title and note length limit for connection notes |
| `limits` | per-day limits (blank = defaults in `config/settings.yaml`) |
| `refresh`, `ai` | headline refresh text and approval, AI helper tick |
| `meta` | `resume_hash`, `baseline`, `edited` (see below) |

## Provenance
`meta.baseline` = the value the resume gave. `meta.edited` = fields where the person's value differs.
Resume-derived fields: target titles, current city, locations, experience years, total years,
each skill's years, your title in notes. (List in `constants.py`.) Everything else is the person's input.

```
scan(pdf, old_profile)
  new profile built from the PDF
  for each resume-derived field:  edited by the person? keep theirs : take the resume's value
  old profile without meta (older version)? values that differ from the resume count as edited
ensure_fresh()   newest PDF has a new hash? -> scan again. Called when the UI loads, the terminal starts,
                 and `jobbot-agent status` runs
mark_edits()     on every save: compare with baseline, update `edited`
reset_field()    put one field back to the resume value ("reset to resume" in the UI)
```

## Badges in the UI
`from resume` (green) · `edited by you` (amber, with reset) · `your input` (blue) · `needs you` (red, empty).

## Rules
- Changing a value never needs a re-scan; re-scanning never undoes a change.
- Do not edit `profile.yaml` by hand while the app is running; use the UI, the terminal `setup`, or `jobbot-agent set`.
