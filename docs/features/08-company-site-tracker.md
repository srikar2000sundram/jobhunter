# 08 Company-site jobs list

**Code:** `src/jobbot/services/tracker.py` · **File:** `data/runs/company_site_jobs.csv` (opens in Excel too)

## What it does
Some jobs on Naukri and LinkedIn cannot be applied to there; they only link to the company's own
site. jobbot saves them so the person can apply themselves.

## Columns
`date, site, job_id, title, company, url, status, note` · status = `todo` / `done` / `skip`.

## Flow
```
naukri.apply_one / linkedin.search_other  -> tracker.add(site, job_id, title, company, url, note)
                                             (no duplicates by site + job id; irrelevant titles are filtered first)
person                                    -> opens the list, applies on the company site, marks it done
```

## Using it
- **Web UI:** Company-site jobs tab, link per job, status dropdown.
- **Terminal:** `todo` (open ones), `todo open N` (opens in the browser), `todo done N`, `todo skip N`, `todo all`.
- LinkedIn extras are labelled "not in Easy Apply search".
