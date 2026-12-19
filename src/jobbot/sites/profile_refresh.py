"""Naukri profile refresh: swap the resume headline between two versions, twice a day.

Version A = the headline that was on the profile before the first swap (saved in data/headline_a.txt).
Version B = the headline the person approved in the Profile tab (profile.yaml > refresh.headline_b).
Morning sets B, evening puts A back. It only edits the headline; it never applies to jobs and
never types a password. jobbot refuses to run until the person has approved version B.
"""
import datetime as dt

from jobbot import prompts as P
from jobbot.config import cfg
from jobbot.constants import HEADLINE_BACKUP_FILE, REFRESH_LOG_FILE
from jobbot.core import common
from jobbot.paths import DATA_DIR


def log(message):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {message}"
    print(line, flush=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_DIR / REFRESH_LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def suggest_headline(prof):
    """A starting point built ONLY from the resume. The person must check and approve it."""
    c, a = prof["candidate"], prof["answers"]
    title = (prof.get("connect") or {}).get("my_title") or ""
    years = a.get("total_years")
    skills = c.get("skills_found_in_resume", [])[: cfg("settings.refresh.suggest_skill_count")]
    parts = [title, f"{int(years)}+ Years" if years else "", ", ".join(skills)]
    return " | ".join(p for p in parts if p)


def default_version(now=None):
    """Which version to set when none is given: morning/evening from config/settings.yaml."""
    now = now or dt.datetime.now()
    morning = cfg("settings.refresh.morning_time")
    evening = cfg("settings.refresh.evening_time")
    hhmm = f"{now:%H:%M}"
    return cfg("settings.refresh.evening_version") if hhmm >= evening or hhmm < morning \
        else cfg("settings.refresh.morning_version")


def decide(current, a_text, b_text, version):
    """Pure logic. Returns (new_a_text, text_to_set, adopted_by_hand).
    - a_text None: first ever swap, the live headline becomes version A.
    - live headline is neither A nor B: it was edited by hand, so it becomes the new A."""
    current = current.strip()
    if a_text is None:
        if current == b_text:
            raise RuntimeError("A_UNKNOWN")
        a_text, adopted = current, False
    elif current not in (a_text, b_text):
        a_text, adopted = current, True
    else:
        adopted = False
    return a_text, (b_text if version == "b" else a_text), adopted


def run(ctx, prof, version=None, **_):
    """Set headline version 'a' or 'b' on the signed-in Naukri account. Returns 0 ok, 1 failed."""
    r = prof.get("refresh") or {}
    b_text = (r.get("headline_b") or "").strip()
    if not b_text or not r.get("approved"):
        log(P.REFRESH_FAILED.format(why=P.REFRESH_NEED_B))
        return 1
    version = version or default_version()
    s, t = cfg("sites.naukri_profile"), cfg("sites.naukri_profile.timeouts_ms")
    name = prof["candidate"]["name"]
    backup = DATA_DIR / HEADLINE_BACKUP_FILE
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        page.goto(s["profile_url"], timeout=t["page"])
        edit = page.get_by_role("button", name=s["edit_button_name"])
        edit.wait_for(timeout=t["button"])
        if name not in page.inner_text("body"):
            raise RuntimeError(P.REFRESH_WRONG_ACCOUNT)
        edit.click()
        box = page.locator(s["text_box"]).first
        box.wait_for(timeout=t["box"])
        current = box.input_value()
        a_saved = backup.read_text(encoding="utf-8").strip() if backup.exists() else None
        try:
            a_text, target, adopted = decide(current, a_saved, b_text, version)
        except RuntimeError:
            raise RuntimeError(P.REFRESH_A_UNKNOWN.format(file=backup.name))
        if a_text != a_saved:
            backup.write_text(a_text, encoding="utf-8")
            if adopted:
                log(f"{name}: {P.REFRESH_ADOPTED}")
        box.fill(target)
        page.locator("button:visible", has_text=s["save_text"]).first.click()
        box.wait_for(state="hidden", timeout=t["box"])
        page.reload()
        page.get_by_role("button", name=s["edit_button_name"]).wait_for(timeout=t["button"])
        page.wait_for_timeout(cfg("settings.refresh.after_save_wait_ms"))
        if target[: s["compare_chars"]] not in " ".join(page.inner_text("body").split()):
            raise RuntimeError(P.REFRESH_NOT_SEEN)
        log(f"{name}: {P.REFRESH_SET.format(v=version.upper())}")
        return 0
    except Exception as e:                      # logged, so a failed scheduled run is visible
        log(f"{name}: {P.REFRESH_FAILED.format(why=str(e).splitlines()[0])}")
        return 1
