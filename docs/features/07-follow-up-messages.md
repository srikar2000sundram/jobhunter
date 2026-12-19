# 07 Follow-up messages (LinkedIn)

**Code:** `src/jobbot/sites/message.py` · **Wording:** `config/templates.yaml > message_plain, message_with_job`
**Who counts as suitable:** `config/filters.yaml > message_people` · **Run:** menu 8, `apply message [dry] [limit=N]`

## What it does
Messages **new connections who are HR, talent acquisition, managers or team leads** with the resume attached.

## Flow
```
run()
  cap = messages_per_day - sent today
  open the connections page, scroll message_scroll_rounds times, take the newest message_scan_recent_connections
  for each person not handled before:
      suitable(headline)?   headline must match "want" (recruiter, talent, HR, manager, lead, head, director...)
                            and not "not_want" (student, intern, founder, sales...)
                            engineers/developers/analysts are excluded unless the headline also says manager/lead/recruiter...
      already sent our resume (message phrase found in the thread)? skip
      build_message():  if the connect step asked this person for a job -> message_with_job (role + job link)
                        otherwise message_plain
      send_one():       open thread -> attach resume PDF -> type text -> Send -> confirm it shows
  results: sent | skip ("no Message link", "resume already sent in this thread") | failed | unknown | dry
```

## Notes
- The resume attached is the PDF in `data/resume/`.
- Message text only comes from the templates in `config/templates.yaml`; nothing is written freshly per person.
