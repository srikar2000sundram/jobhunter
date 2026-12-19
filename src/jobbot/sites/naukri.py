"""Naukri apply: search last-24h jobs, click Apply on direct-apply jobs, answer the chat
questions from the profile only, skip anything unknown.

Flow (same as the manual runs):
  search page -> job links -> job page -> apply button text must be "Apply" -> real click
  -> result is the saveApply URL (multiApplyResp code) or a chat drawer.
Stops at the daily cap and at the Naukri quota message; never bypasses a limit.
URLs, selectors and wording come from config/sites.yaml; numbers from config/settings.yaml.
"""
import json
import re
import urllib.parse

from jobbot.services import tracker
from jobbot.core.answers import Answers
from jobbot.core.common import (limit_for, RunLog, applied_today, bump, company_blocked, mark_seen, pause,
                    seen_ids, settle, title_blocked, title_relevant)
from jobbot.config import cfg

SITE = "naukri"


def S(key):
    return cfg("sites.naukri." + key)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def search_urls(prof):
    p = prof["preferences"]
    locs = p.get("locations") or [None]
    urls = []
    for t in p["target_titles"][:cfg("settings.search.naukri_max_titles")]:
        for loc in locs:
            if loc and loc.lower() == "remote":
                loc = None
            urls.append(S("search_url").format(
                slug=slug(t), loc=S("location_part").format(city=slug(loc)) if loc else "",
                years=p.get("experience_years") or 0, days=cfg("settings.search.naukri_job_age_days")))
    return list(dict.fromkeys(urls))


def collect(page, prof):
    jobs = {}
    sel = S("selectors.result_link")
    urls = search_urls(prof)
    for u in urls:
        try:
            page.goto(u, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_selector(sel, timeout=15000)
        except Exception:
            continue
        for a in page.locator(sel).all():
            href = (a.get_attribute("href") or "").split("?")[0]
            m = re.search(r"(\d{10,14})$", href)
            if not m or m.group(1) in jobs:
                continue
            jobs[m.group(1)] = {"url": href, "title": a.inner_text().strip()}
        pause(prof, cfg("settings.pacing.search_pause_seconds"))
    print(f"Found {len(jobs)} candidate jobs from {len(urls)} searches.")
    return jobs


def _result_from_url(url):
    m = re.search(S("result_param") + r"=([^&]+)", url)
    if not m:
        return None
    try:
        return list(json.loads(urllib.parse.unquote(m.group(1))).values())[0]
    except Exception:
        return None


def _drawer_visible(page):
    d = page.locator(S("selectors.chat_drawer"))
    return d.count() > 0 and d.first.is_visible()


def _last_question(page):
    msgs = page.locator(S("selectors.chat_bot_message"))
    n = msgs.count()
    return msgs.nth(n - 1).inner_text().strip() if n else ""


def _close_chat(page):
    x = page.locator(S("selectors.chat_close"))
    if x.count():
        try:
            x.first.click(timeout=3000)
        except Exception:
            pass


def _click_text(page, text):
    el = page.locator(S("selectors.chat_drawer")).get_by_text(text, exact=True)
    if el.count():
        el.first.click(timeout=4000)
        return True
    return False


def handle_chat(page, answers):
    """Return 'answered', 'skipped:<q>' or 'closed:<why>'. Never guesses."""
    skipped, last_q = [], None
    skip_txt, save_txt = S("text.skip_question"), S("text.save")
    for _ in range(cfg("settings.actions.naukri_chat_max_steps")):
        settle(page, "naukri_chat_step")
        if S("result_page_marker") in page.url or not _drawer_visible(page):
            return "answered" if not skipped else "skipped:" + " | ".join(skipped)
        q = _last_question(page)
        if not q:
            continue
        if q == last_q:                       # no progress: bail out safely
            _close_chat(page)
            return "closed:stuck on '%s'" % q[:60]
        last_q = q
        radios = page.locator(S("selectors.chat_radio"))
        text_box = page.locator(S("selectors.chat_text_box"))
        if radios.count():
            labels = [l.strip() for l in page.locator(S("selectors.chat_radio_label")).all_inner_texts()]
            pick = answers.for_choice(q, labels)
            if pick is None:
                if not _click_text(page, skip_txt):
                    _close_chat(page)
                    return "closed:unknown choice '%s'" % q[:60]
                skipped.append(q[:60])
                continue
            page.locator(S("selectors.chat_radio_label"), has_text=pick).first.click()
            _click_text(page, save_txt)
        elif text_box.count() and text_box.first.is_visible():
            ans = answers.for_text(q)
            if ans is None:
                if not _click_text(page, skip_txt):
                    _close_chat(page)
                    return "closed:unknown question '%s'" % q[:60]
                skipped.append(q[:60])
                continue
            box = text_box.first
            for _try in range(2):             # chat sometimes drops/adds characters
                box.click()
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                page.keyboard.type(ans, delay=cfg("settings.actions.naukri_typing_delay_ms"))
                if box.inner_text().strip() == ans:
                    break
            else:
                _close_chat(page)
                return "closed:typing check failed"
            _click_text(page, save_txt)
        else:
            _close_chat(page)
            return "closed:unsupported question type '%s'" % q[:60]
    _close_chat(page)
    return "closed:too many steps"


def apply_one(page, prof, answers, job_id, job, dry):
    page.goto(job["url"], wait_until="domcontentloaded", timeout=45000)
    settle(page, "naukri_job")
    if S("job_path_marker") not in page.url:
        return "skip", "redirected away from the job page"
    head = page.title()
    why = company_blocked(prof, head)
    if why:
        return "skip", f"blocked company '{why}'"
    btn = page.locator(S("selectors.apply_button"))
    if btn.count() == 0:
        if page.locator(S("selectors.company_site_button")).count():
            parts = [x.strip() for x in head.split(" - ")]
            company = parts[2] if len(parts) > 2 else ""
            added = tracker.add(SITE, job_id, job["title"], company, job["url"],
                                "Apply on company site (button on the Naukri page)")
            return "company-site", "saved to todo list" if added else "already in todo list"
        return "skip", "no apply button"
    label = btn.first.inner_text().strip().lower()
    if label != S("text.apply_label"):
        return "skip", f"button says '{label}'"
    if dry:
        return "dry", "would apply"
    btn.first.click()
    for _ in range(10):
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.apply_poll"))
        if S("result_page_marker") in page.url or _drawer_visible(page):
            break
    codes = S("result_codes")
    if (S("text.quota_message") in page.content().lower()[:200000]
            and S("result_page_marker") not in page.url and not _drawer_visible(page)):
        return "QUOTA", "Naukri daily quota message"
    note = ""
    if _drawer_visible(page):
        note = handle_chat(page, answers)
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_chat"))
    code = _result_from_url(page.url)
    if code == codes["applied"]:
        return "applied", note
    if code == codes["already"]:
        return "already", note
    if code == codes["quota"]:
        return "QUOTA", str(code)
    if code == codes["chat_blocked"]:
        return "chat-blocked", note
    if S("result_page_marker") in page.url:
        return "unknown", f"code {code} {note}"
    return "not-applied", note or "no confirmation page"


def run(ctx, prof, limit=None, dry=False):
    log = RunLog(SITE)
    answers = Answers(prof)
    cap = limit_for(prof, "naukri_applies_per_day") - applied_today(SITE)
    if limit:
        cap = min(cap, limit)
    if cap <= 0 and not dry:
        print("Daily cap already reached for Naukri today. Stopping.")
        return log
    page = ctx.new_page()
    try:
        page.goto(S("check_url"), wait_until="domcontentloaded")
        page.wait_for_timeout(cfg("settings.pacing.micro_ms.login_check"))
        if S("not_signed_in_url_hint") in page.url.lower():
            print("Not signed in to Naukri. Run: login naukri")
            return log
        jobs = collect(page, prof)
        done, applied = seen_ids(SITE), 0
        for jid, job in jobs.items():
            if jid in done:
                continue
            bad = title_blocked(prof, job["title"])
            if not bad and not title_relevant(prof, job["title"]):
                bad = "no keyword from your titles/skills"
            if bad:
                log.add(jid, job["title"], "skip", f"not relevant: {bad}", job["url"])
                mark_seen(SITE, jid)
                continue
            if applied >= cap and not dry:
                print(f"Reached cap of {cap} for this run. Stopping.")
                break
            try:
                res, note = apply_one(page, prof, answers, jid, job, dry)
            except Exception as e:
                res, note = "error", str(e)[:100]
            log.add(jid, job["title"], res, note, job["url"])
            if res != "dry":
                mark_seen(SITE, jid)
            if res == "QUOTA":
                print("Naukri daily quota reached. Stopping (not trying to get around it).")
                break
            if res == "applied":
                applied += 1
                bump(SITE)
            pause(prof)
    finally:
        page.close()
    return log
