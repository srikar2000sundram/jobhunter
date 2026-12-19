# 04 Naukri apply

**Code:** `src/jobbot/sites/naukri.py` · **Settings:** `config/sites.yaml > naukri`, `config/settings.yaml > search, pacing, actions`
**Run:** menu 4, `apply naukri [dry] [limit=N]`, UI Run tab

## What it does
Searches recent Naukri jobs for the person's titles and cities, clicks **Apply** on direct-apply jobs,
answers the chat questions from the profile, and logs each job.

## Flow
```
run(ctx, profile)
  cap = daily limit - already applied today (and --limit if given)
  open naukri profile page; sign-in page? -> stop ("Run: login naukri")
  collect()          search_urls(): one URL per title x location (titles up to naukri_max_titles,
                     last naukri_job_age_days days, your experience years) -> job links
  for each job not seen before:
      blocked title word / no keyword from your titles+skills?  -> log "skip", mark seen
      cap reached? -> stop
      apply_one():
          open job page
          redirected away / blocked company -> "skip"
          no Apply button but a company-site button?  -> saved to the company-site list, result "company-site"
          button text "Apply"?  real click
          result from the save URL code:  applied | already | QUOTA | chat-blocked | unknown | not-applied
          chat drawer opened? -> handle_chat():
                read last bot question -> Answers (feature 03)
                radio options -> click the matching label; text box -> type; unknown -> "Skip this question"
                more than naukri_chat_max_steps (14) steps or nothing answerable -> close the chat
      log row, pause a random 6-14 s (settings), bump counter
      QUOTA -> stop for the day
```

## Results written to the run log
`applied`, `already`, `company-site`, `skip`, `dry`, `QUOTA`, `chat-blocked`, `unknown`, `not-applied`, `error`, each with a note.

## Safety
- Stops at Naukri's daily quota message; never tries to get around it.
- Dry run opens pages and lists jobs but clicks nothing.
- Selectors and wording are in `config/sites.yaml`; fix them there if Naukri changes its pages.
