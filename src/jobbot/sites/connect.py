"""LinkedIn connection requests to the people hiring for a role.

Flow: relevant Easy Apply job -> "Meet the hiring team" people -> profile -> Connect (or
More > Connect) -> Add a note naming the role, company and job ID -> Send.
Skips people already connected or pending. Stops at the daily cap and at LinkedIn's weekly
invitation limit. Never works around either.
Note wording: config/templates.yaml. Selectors and button text: config/sites.yaml.
"""
import json
import re

from jobbot.sites import linkedin
from jobbot.core.common import (limit_for, RUNS, RunLog, applied_today, bump, company_blocked, mark_seen, pause,
                    seen_ids, settle, title_blocked, title_relevant)
from jobbot.config import cfg

SITE = "linkedin_connect"


def S(key):
    return cfg("sites.linkedin." + key)


def T(key):
    return re.compile(S("text." + key), re.I)


HIRING_JS = """
(heading) => {
  const re = new RegExp(heading, 'i');
  const h = [...document.querySelectorAll('h2,h3,span,div')].find(e => re.test((e.innerText || '').trim()));
  if (!h) return [];
  let c = h;
  for (let i = 0; i < 6 && c && !c.querySelector('a[href*="/in/"]'); i++) c = c.parentElement;
  if (!c) return [];
  const out = [];
  for (const a of c.querySelectorAll('a[href*="/in/"]')) {
    const href = a.href.split('?')[0];
    if (out.some(o => o.href === href)) continue;
    const name = (a.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean)[0] || '';
    out.push({href, name});
  }
  return out;
}
"""


def about_text(prof):
    """', a <title> (3+ yrs, skills...)' built only from the profile and resume skills."""
    cfgc = prof.get("connect") or {}
    n = cfg("settings.notes.default_skill_count_in_note")
    skills = [s for s in prof["candidate"].get("skills_found_in_resume", []) if len(s) > 2][:n]
    years = prof["preferences"].get("experience_years")
    detail = ", ".join(([f"{years}+ yrs"] if years else []) + skills)
    if cfgc.get("my_title"):
        return f", a {cfgc['my_title']} ({detail})"
    return f" ({detail})" if detail else ""


def build_note(prof, person, job, job_id):
    cc = prof.get("connect") or {}
    tpl = cfg("templates.connect_note")
    first = (person["name"].split() or [cfg("templates.fallback_first_name")])[0]
    fields = dict(first=first, name=prof["candidate"]["name"], role=job["title"],
                  company=job["company"] or cfg("templates.fallback_company"), job_id=job_id)
    limit = int(cc.get("note_limit") or cfg("settings.notes.default_note_limit"))
    note = tpl.format(about=about_text(prof), **fields)
    if len(note) > limit:                       # shorten: drop the about part first
        note = tpl.format(about="", **fields)
    return note if len(note) <= limit else None


def save_contact(href, name, job_id, job):
    """Remember who we asked and for which role, so the follow-up message can name it."""
    f = RUNS / "contacts.json"
    RUNS.mkdir(parents=True, exist_ok=True)
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    d[href] = {"name": name, "job_id": job_id, "title": job["title"],
               "company": job["company"], "messaged": False}
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")


def _first_visible(loc):
    for i in range(loc.count()):
        if loc.nth(i).is_visible():
            return loc.nth(i)
    return None


def connect_to(page, person, note, dry):
    page.goto(person["href"], wait_until="domcontentloaded", timeout=45000)
    settle(page, "linkedin_profile")
    body = page.inner_text("body")[:3000]
    if re.search(r"\bPending\b", body[:1500]):
        return "skip", "already pending"
    main = page.locator("main")
    btn = _first_visible(main.get_by_role("button", name=T("connect_button")))
    if btn is None:
        more = _first_visible(main.get_by_role("button", name=T("more_button")))
        if more is None:
            return "skip", "no Connect/More button (probably already connected)"
        more.click()
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.menu_open"))
        btn = _first_visible(page.get_by_role("menuitem", name=T("connect_menu_item")))
        if btn is None:
            btn = _first_visible(page.locator(S("selectors.menu")).get_by_text(re.compile(r"^Connect$")))
        if btn is None:
            page.keyboard.press("Escape")
            return "skip", "Connect not offered (Follow only or already connected)"
    if dry:
        return "dry", note
    btn.click()
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_connect_click"))
    if T("weekly_invite_limit").search(page.inner_text("body")):
        return "LIMIT", "LinkedIn weekly invitation limit"
    add = _first_visible(page.get_by_role("button", name=T("add_note_button")))
    if add is None:
        page.keyboard.press("Escape")
        return "skip", "no 'Add a note' option"
    add.click()
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.note_box"))
    box = _first_visible(page.locator(S("selectors.note_box")))
    if box is None:
        page.keyboard.press("Escape")
        return "failed", "note box not found"
    box.fill(note)
    send = _first_visible(page.get_by_role("button", name=T("send_button")))
    if send is None or not send.is_enabled():
        page.keyboard.press("Escape")
        return "failed", "Send button unavailable"
    send.click()
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_invite_send"))
    after = page.inner_text("body")
    if T("weekly_invite_limit").search(after):
        return "LIMIT", "LinkedIn weekly invitation limit"
    if T("invite_sent").search(after):
        return "sent", note[:60]
    return "unknown", "no confirmation seen"


def run(ctx, prof, limit=None, dry=False):
    log = RunLog(SITE)
    ac = cfg("settings.actions")
    cap = limit_for(prof, "connection_requests_per_day") - applied_today(SITE, "sent")
    if limit:
        cap = min(cap, limit)
    if cap <= 0 and not dry:
        print("Daily connection cap already reached. Stopping.")
        return log
    page = ctx.new_page()
    try:
        page.goto(S("feed_url"), wait_until="domcontentloaded")
        settle(page, "linkedin_feed")
        if re.search(S("not_signed_in_url_pattern"), page.url):
            print("Not signed in to LinkedIn. Run: login linkedin")
            return log
        jobs = linkedin.search(prof)
        done = seen_ids(SITE)
        sent = scanned = 0
        stop = False
        for jid, job in jobs.items():
            if stop or scanned >= ac["connect_max_jobs_per_run"] or (sent >= cap and not dry):
                break
            if (title_blocked(prof, job["title"]) or not title_relevant(prof, job["title"])
                    or company_blocked(prof, job["company"])):
                continue
            scanned += 1
            try:
                page.goto(S("job_url").format(job_id=jid), wait_until="domcontentloaded", timeout=45000)
                settle(page, "linkedin_hiring_team")
                people = page.evaluate(HIRING_JS, S("text.hiring_team_heading"))
            except Exception as e:
                log.add(jid, job["title"], "error", str(e)[:80])
                continue
            for person in people[:ac["connect_people_per_job"]]:
                if person["href"] in done:
                    continue
                note = build_note(prof, person, job, jid)
                if note is None:
                    log.add(jid, person["name"], "skip", "note longer than limit", person["href"])
                    continue
                try:
                    res, why = connect_to(page, person, note, dry)
                except Exception as e:
                    res, why = "error", str(e)[:80]
                log.add(jid, f'{person["name"]} ({job["title"][:30]} @ {job["company"][:20]})',
                        res, why, person["href"])
                if res != "dry":
                    mark_seen(SITE, person["href"])
                    done.add(person["href"])
                if res == "LIMIT":
                    print("LinkedIn invitation limit reached. Stopping (not working around it).")
                    stop = True
                    break
                if res == "sent":
                    save_contact(person["href"], person["name"], jid, job)
                    sent += 1
                    bump(SITE, "sent")
                    if sent >= cap:
                        break
                pause(prof)
        print(f"Scanned {scanned} jobs.")
    finally:
        page.close()
    return log
