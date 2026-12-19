"""LinkedIn Easy Apply: public search for last-24h Easy Apply jobs, then drive the Easy Apply
form with answers from the profile only.

Unknown question => close and discard the application (never guess).
Stops at LinkedIn's daily-limit or "temporarily paused" messages; never works around them.
URLs, selectors and wording come from config/sites.yaml; numbers from config/settings.yaml.
"""
import html
import re
import urllib.parse

import requests

from jobbot.services import tracker
from jobbot.core.answers import Answers
from jobbot.core.common import (limit_for, RunLog, applied_today, bump, company_blocked, mark_seen, pause,
                    seen_ids, settle, title_blocked, title_relevant)
from jobbot.config import cfg

SITE = "linkedin"


def S(key):
    return cfg("sites.linkedin." + key)


def T(key):
    return re.compile(S("text." + key), re.I)


# Reads the open Easy Apply dialog and tags every field with data-jb so Python can fill it.
EXTRACT_JS = """
() => {
  const m = document.querySelector('__DIALOG__'); if (!m) return null;
  let n = 0; const out = []; const done = new Set();
  const lab = i => { const t = (i.labels && i.labels[0]) ? i.labels[0].innerText : (i.getAttribute('aria-label') || ''); return t.replace(/\\*/g, '').trim(); };
  for (const i of m.querySelectorAll('input,select,textarea')) {
    if (i.type === 'hidden' || i.type === 'file' || done.has(i)) continue;
    if (i.type === 'radio') {
      const fs = i.closest('fieldset'); const rs = fs ? [...fs.querySelectorAll('input[type=radio]')] : [i];
      rs.forEach(r => done.add(r));
      const q = fs ? (((fs.querySelector('legend') || {}).innerText) || fs.innerText).split('\\n')[0] : '';
      const opts = rs.map(r => { const id = 'jb' + (n++); r.setAttribute('data-jb', id);
        const t = ((r.labels && r.labels[0]) ? r.labels[0].innerText : r.value).trim(); return {id, t, checked: r.checked}; });
      out.push({kind: 'radio', label: q.replace(/\\*/g, '').trim(), opts});
      continue;
    }
    const id = 'jb' + (n++); i.setAttribute('data-jb', id);
    if (i.type === 'checkbox') { out.push({kind: 'checkbox', id, label: lab(i), checked: i.checked}); continue; }
    if (i.tagName === 'SELECT') { out.push({kind: 'select', id, label: lab(i), idx: i.selectedIndex, opts: [...i.options].map(o => o.text.trim())}); continue; }
    out.push({kind: 'text', id, label: lab(i), value: i.value});
  }
  return {fields: out, text: m.innerText.slice(0, 400)};
}
"""


def exp_codes(years):
    years = years or 0
    for rule in cfg("settings.search.experience_codes"):
        if years <= rule["max_years"]:
            return rule["codes"]
    return ""


def search(prof, pages=None, easy=True):
    """Guest search. Returns {job_id: {title, company}}."""
    st = cfg("settings.search")
    pages = pages or st["linkedin_pages"]
    size = st["linkedin_page_size"]
    p = prof["preferences"]
    locs = p.get("locations") or [st["default_location"]]
    headers = {"User-Agent": S("user_agent")}
    jobs = {}
    for t in p["target_titles"][:st["linkedin_max_titles"]]:
        for loc in locs:
            for start in range(0, pages * size, size):
                q = {"keywords": t, "location": loc, "f_TPR": f"r{st['linkedin_posted_within_seconds']}",
                     "f_E": exp_codes(p.get("experience_years")), "sortBy": "DD", "start": start}
                if easy:
                    q["f_AL"] = "true"
                try:
                    r = requests.get(S("guest_search_url") + "?" + urllib.parse.urlencode(q),
                                     headers=headers, timeout=cfg("settings.actions.http_timeout_seconds"))
                except Exception:
                    break
                if r.status_code != 200:
                    break
                cards = r.text.split("<li>")[1:]
                if not cards:
                    break
                for c in cards:
                    m = re.search(r"urn:li:jobPosting:(\d+)", c)
                    if not m or m.group(1) in jobs:
                        continue
                    ti = re.search(r'base-search-card__title">\s*(.*?)\s*<', c, re.S)
                    co = re.search(r'base-search-card__subtitle">.*?>\s*(.*?)\s*<', c, re.S)
                    jobs[m.group(1)] = {"title": html.unescape(ti.group(1)) if ti else "",
                                        "company": html.unescape(co.group(1)) if co else ""}
    print(f"Found {len(jobs)} {'Easy Apply ' if easy else ''}candidates.")
    return jobs


def search_other(prof, easy_ids):
    """Jobs from the same searches that are NOT in the Easy Apply results: saved to the todo
    list as 'not in Easy Apply search' (they may need the company site)."""
    cap, n = cfg("settings.search.linkedin_other_jobs_limit"), 0
    for jid, j in search(prof, pages=1, easy=False).items():
        if (jid in easy_ids or title_blocked(prof, j["title"]) or not title_relevant(prof, j["title"])
                or company_blocked(prof, j["company"])):
            continue
        if tracker.add(SITE, jid, j["title"], j["company"], S("job_url").format(job_id=jid),
                       "not in Easy Apply search; check the Apply button"):
            n += 1
        if n >= cap:
            break
    print(f"Saved {n} non-Easy-Apply jobs to the todo list.")


def _fill(page, fields, ans):
    """Fill what we can. Returns the questions we could not answer."""
    unknown, c = [], ans.c
    for f in fields:
        k, label = f["kind"], f.get("label", "")
        ll = label.lower()
        if k == "text":
            if f["value"].strip():
                continue
            if re.search(r"phone|mobile", ll) and c.get("phone"):
                val = re.sub(r"\D", "", c["phone"])[-10:]
            elif re.search(r"e-?mail", ll) and c.get("email"):
                val = c["email"]
            else:
                val = ans.for_text(label)
            if val is None:
                unknown.append(label or "text field")
                continue
            page.locator(f'[data-jb="{f["id"]}"]').fill(str(val))
        elif k == "select":
            if f["idx"] > 0 or re.search(r"country code", ll):
                continue
            pick = ans.for_choice(label, f["opts"][1:])
            if pick is None:
                unknown.append(label or "dropdown")
                continue
            page.locator(f'[data-jb="{f["id"]}"]').select_option(label=pick)
        elif k == "radio":
            if any(o["checked"] for o in f["opts"]) or len(f["opts"]) > 6:
                continue
            pick = ans.for_choice(label, [o["t"] for o in f["opts"]])
            if pick is None:
                unknown.append(label or "choice")
                continue
            opt = next(o for o in f["opts"] if o["t"] == pick)
            page.locator(f'[data-jb="{opt["id"]}"]').click(force=True)
        # checkboxes (follow company etc.) are left alone
    return unknown


def _button(page, key):
    dlg = page.locator(S("dialog")).first
    b = dlg.get_by_role("button", name=T(key))
    return b.first if b.count() else None


def _close(page):
    dlg = page.locator(S("dialog")).first
    x = dlg.get_by_role("button", name=T("dismiss_button"))
    if x.count():
        x.first.click()
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.dialog_close"))
    d = page.get_by_role("button", name=T("discard_button"))
    if d.count():
        d.first.click()
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.form_fill"))


def drive_form(page, ans):
    """Returns ('submitted', '') or ('failed', reason)."""
    js = EXTRACT_JS.replace("__DIALOG__", S("dialog"))
    for _ in range(cfg("settings.actions.linkedin_form_max_steps")):
        info = page.evaluate(js)
        if not info:
            return "failed", "no dialog"
        if T("sent").search(info["text"]):
            return "submitted", ""
        unknown = _fill(page, info["fields"], ans)
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.form_fill"))
        if unknown:
            _close(page)
            return "failed", "unknown question: " + " | ".join(u[:50] for u in unknown[:3])
        b = _button(page, "submit_button") or _button(page, "review_button") or _button(page, "next_button")
        if b is None:
            _close(page)
            return "failed", "no next button"
        was_submit = bool(T("submit_button").search((b.inner_text() or b.get_attribute("aria-label") or "").strip()))
        b.click()
        settle(page, "linkedin_form_step")
        err = page.locator(S("selectors.form_error"))
        if err.count() and err.first.inner_text().strip():
            _close(page)
            return "failed", "form error: " + err.first.inner_text().strip()[:80]
        if was_submit:
            return "submitted", ""
    _close(page)
    return "failed", "too many steps"


def apply_one(page, prof, ans, jid, job, dry):
    page.goto(S("job_url").format(job_id=jid), wait_until="domcontentloaded", timeout=45000)
    settle(page, "linkedin_job")
    top = page.inner_text("body")[:4000]
    if T("already_applied").search(top) and "Easy Apply" not in top[:1500]:
        return "already", ""
    btn = page.locator("button, a").filter(has_text=T("easy_apply")).first
    if btn.count() == 0:
        ext = page.locator("button, a").filter(has_text=T("external_apply")).first
        if ext.count():
            added = tracker.add(SITE, jid, job["title"], job["company"], S("job_url").format(job_id=jid),
                                "Apply button leads to company site")
            return "company-site", "saved to todo list" if added else "already in todo list"
        return "skip", "no Easy Apply button"
    if dry:
        return "dry", "would apply"
    btn.click()
    settle(page, "linkedin_after_click")
    body = page.inner_text("body")
    if T("daily_limit").search(body):
        return "LIMIT", "daily Easy Apply limit"
    if T("paused").search(body):
        return "PAUSED", "LinkedIn asked to slow down"
    return drive_form(page, ans)


def run(ctx, prof, limit=None, dry=False):
    log = RunLog(SITE)
    ans = Answers(prof)
    cap = limit_for(prof, "linkedin_applies_per_day") - applied_today(SITE)
    if limit:
        cap = min(cap, limit)
    if cap <= 0 and not dry:
        print("Daily cap already reached for LinkedIn today. Stopping.")
        return log
    page = ctx.new_page()
    try:
        page.goto(S("feed_url"), wait_until="domcontentloaded")
        settle(page, "linkedin_feed")
        if re.search(S("not_signed_in_url_pattern"), page.url):
            print("Not signed in to LinkedIn. Run: login linkedin")
            return log
        jobs = search(prof)
        try:
            search_other(prof, set(jobs))
        except Exception as e:
            print("Could not build the non-Easy-Apply list:", str(e)[:80])
        done, applied = seen_ids(SITE), 0
        for jid, job in jobs.items():
            if jid in done:
                continue
            link = S("job_url").format(job_id=jid)
            bad = title_blocked(prof, job["title"])
            if not bad and not title_relevant(prof, job["title"]):
                bad = "no keyword from your titles/skills"
            if bad:
                log.add(jid, job["title"], "skip", f"not relevant: {bad}", link)
                mark_seen(SITE, jid)
                continue
            cb = company_blocked(prof, job["company"])
            if cb:
                log.add(jid, job["title"], "skip", f"blocked company '{cb}'", link)
                mark_seen(SITE, jid)
                continue
            if applied >= cap and not dry:
                print(f"Reached cap of {cap} for this run. Stopping.")
                break
            try:
                res, note = apply_one(page, prof, ans, jid, job, dry)
            except Exception as e:
                res, note = "error", str(e)[:100]
            log.add(jid, f'{job["title"]} @ {job["company"]}', res, note, link)
            if res != "dry":
                mark_seen(SITE, jid)
            if res in ("LIMIT", "PAUSED"):
                print("LinkedIn limit/pause message seen. Stopping; try again later.")
                break
            if res == "submitted":
                applied += 1
                bump(SITE)
            pause(prof)
    finally:
        page.close()
    return log
