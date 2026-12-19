# 01 Resume parsing

**Code:** `src/jobbot/core/resume_parser.py` · **Settings:** `config/skills.yaml`, `config/filters.yaml` (city words)

## What it does
Turns a resume PDF into facts: name, email, phone, city, total years, jobs (title, company, city,
dates), degrees, skills found, and a *minimum* number of years per skill.

## Why
The resume is the single source of truth. Everything jobbot later searches or answers starts here.

## How it works
```
PDF --pypdf--> text lines
  1. contact details      email / phone patterns (skills.yaml)
  2. parse_roles()        a line containing a date range ("Jul 2021 - Present") starts a job
                          - text before the dates = title (and "Title, Company, City" if on one line)
                          - next line = company and city, split by _split_company_city()
                          - lines with university/degree words are education, NOT jobs
                          - the job block = text until the next job header
  3. months per job       start and end month (Present = this month)
  4. skill_years_from_roles()
                          for every skill word found in a job block, add that job's months;
                          round down to 6-month steps (skills.yaml > skill_years_step_months)
  5. total years          the resume's own "N+ years" wins, else the sum of job months
  6. build_profile()      titles, city, locations, years, skills -> a profile dictionary
```

## Things to know
- Years per skill are a **minimum** counted from dates. They are suggestions until the person confirms.
- Only skill words listed in `config/skills.yaml` are searched, and only words really in the file are reported.
- Tested on two real resumes (two layouts). A scanned image PDF has no text and will give nothing.
- `file_hash()` gives a short fingerprint of the PDF; it is how a changed resume is detected.

## Change it
Add skills, aliases, title suggestions or date patterns in `config/skills.yaml`. No code change needed.
