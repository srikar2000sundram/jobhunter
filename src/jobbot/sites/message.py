"""Follow-up messages to new LinkedIn connections, with the resume attached.

Flow: connections page (newest first) -> only HR / talent acquisition / managers / team leads
-> open the message thread -> skip if our resume was already sent -> attach resume, type the
message, Send. If we asked this person for a specific job (connect step) the message names
that role and its LinkedIn job ID; otherwise the plain template is used.
Who counts as "suitable": config/filters.yaml > message_people. Wording: config/templates.yaml.
"""
import json
import re

from jobbot.core.common import RUNS, RunLog, limit_for, applied_today, bump, mark_seen, pause, seen_ids, settle
from jobbot.config import cfg
from jobbot.sites.connect import about_text

SITE = "linkedin_message"


def S(key):
    return cfg("sites.linkedin." + key)


def MP(key):
    return cfg("filters.message_people." + key)


CARDS_JS = """
(sel) => {
  const out = [];
  for (const li of document.querySelectorAll(sel)) {
    const a = li.querySelector('a[href*="/in/"]'); if (!a) continue;
    const msg = li.querySelector('a[href*="compose"]');
    const lines = li.innerText.split('\\n').map(s => s.trim()).filter(Boolean);
    out.push({href: a.href.split('?')[0], name: lines[0] || '', headline: lines[1] || '',
              compose: msg ? msg.href : ''});
  }
  return out;
}
"""


def suitable(headline):
    if re.search(MP("not_want"), headline, re.I) or not re.search(MP("want"), headline, re.I):
        return False
    if re.search(MP("engineer_words"), headline, re.I) and \
            not re.search(MP("engineer_exception"), headline, re.I):
        return False
    return True


def _contacts():
    f = RUNS / "contacts.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _mark_messaged(href):
    d = _contacts()
    if href in d:
        d[href]["messaged"] = True
        (RUNS / "contacts.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


def build_message(prof, person, contact):
    fields = dict(first=(person["name"].split() or [cfg("templates.fallback_first_name")])[0],
                  name=prof["candidate"]["name"], about=about_text(prof))
    if contact:
        return cfg("templates.message_with_job").format(
            role=contact["title"], company=contact["company"] or cfg("templates.fallback_company"),
            job_id=contact["job_id"], job_link=S("job_url").format(job_id=contact["job_id"]), **fields)
    return cfg("templates.message_plain").format(**fields)


def send_one(page, prof, person, text, dry):
    resume = prof["candidate"]["resume_file"]
    if not person["compose"]:
        return "skip", "no Message link"
    page.goto(person["compose"], wait_until="domcontentloaded", timeout=45000)
    settle(page, "linkedin_thread")
    thread = page.inner_text("body").lower()
    stem = re.sub(r"\.pdf$", "", resume.replace("\\", "/").split("/")[-1], flags=re.I).lower()
    if MP("already_sent_phrase") in thread or stem in thread:
        return "skip", "resume already sent in this thread"
    if dry:
        return "dry", text[:80]
    files = page.locator(S("selectors.file_input"))
    if files.count() == 0:
        return "failed", "no attach input"
    files.nth(files.count() - 1).set_input_files(resume)
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_attach"))
    box = page.locator(S("selectors.message_box")).last
    box.click()
    page.keyboard.insert_text(text)
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_typing"))
    send = page.get_by_role("button", name=re.compile(r"^Send$", re.I)).last
    if not send.is_enabled():
        return "failed", "Send disabled (attachment still loading?)"
    send.click()
    page.wait_for_timeout(cfg("settings.pacing.micro_ms.after_message_send"))
    if MP("sent_confirm_phrase") in page.inner_text("body").lower() and not box.inner_text().strip():
        return "sent", text[:60]
    return "unknown", "could not confirm in the thread"


def run(ctx, prof, limit=None, dry=False):
    log = RunLog(SITE)
    ac = cfg("settings.actions")
    cap = limit_for(prof, "messages_per_day") - applied_today(SITE, "sent")
    if limit:
        cap = min(cap, limit)
    if cap <= 0 and not dry:
        print("Daily message cap already reached. Stopping.")
        return log
    page = ctx.new_page()
    try:
        page.goto(S("connections_url"), wait_until="domcontentloaded")
        settle(page, "linkedin_connections")
        if re.search(S("not_signed_in_url_pattern"), page.url):
            print("Not signed in to LinkedIn. Run: login linkedin")
            return log
        for _ in range(ac["message_scroll_rounds"]):      # load more recent connections
            page.mouse.wheel(0, 2500)
            page.wait_for_timeout(cfg("settings.pacing.micro_ms.scroll_step"))
        people = page.evaluate(CARDS_JS, S("selectors.connection_card"))[:ac["message_scan_recent_connections"]]
        contacts, done, sent = _contacts(), seen_ids(SITE), 0
        print(f"Looked at {len(people)} newest connections.")
        for p in people:
            if p["href"] in done or (sent >= cap and not dry):
                continue
            if not suitable(p["headline"]):
                continue
            contact = contacts.get(p["href"])
            if contact and contact.get("messaged"):
                continue
            text = build_message(prof, p, contact)
            try:
                res, why = send_one(page, prof, p, text, dry)
            except Exception as e:
                res, why = "error", str(e)[:80]
            log.add(contact["job_id"] if contact else "", f'{p["name"]} ({p["headline"][:40]})',
                    res, why, p["href"])
            if res != "dry":
                mark_seen(SITE, p["href"])
            if res == "sent":
                _mark_messaged(p["href"])
                bump(SITE, "sent")
                sent += 1
            if res in ("sent", "unknown", "failed"):
                pause(prof)
    finally:
        page.close()
    return log
