"""Shared helpers: paths, profile, run log, daily counters, seen-jobs, pacing, browser."""
import csv
import datetime as dt
import json
import random
import re
import time
from pathlib import Path

import yaml

from jobbot.config import cfg

from jobbot.paths import CHROME_CHANNEL_ENV, BROWSER_DIR, DATA_DIR, PROFILE, RESUME_DIR, ROOT, RUNS, STATE

HOME = ROOT                              # kept for older callers


def load_profile():
    if not PROFILE.exists():
        return None
    return yaml.safe_load(PROFILE.read_text(encoding="utf-8"))


def save_profile(prof):
    PROFILE.write_text(yaml.safe_dump(prof, sort_keys=False, allow_unicode=True),
                       encoding="utf-8")


def _state():
    RUNS.mkdir(parents=True, exist_ok=True)
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def _write_state(s):
    RUNS.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, indent=1), encoding="utf-8")


def today():
    return dt.date.today().isoformat()


def applied_today(site, kind="applies"):
    return _state().get(today(), {}).get(f"{site}_{kind}", 0)


def bump(site, kind="applies"):
    s = _state()
    d = s.setdefault(today(), {})
    d[f"{site}_{kind}"] = d.get(f"{site}_{kind}", 0) + 1
    _write_state(s)


def seen_ids(site):
    return set(_state().get("seen", {}).get(site, []))


def mark_seen(site, job_id):
    s = _state()
    lst = s.setdefault("seen", {}).setdefault(site, [])
    if job_id not in lst:
        lst.append(job_id)
    _write_state(s)


def limit_for(prof, key):
    """Daily limit from the profile, else the default in config/settings.yaml."""
    v = (prof.get("limits") or {}).get(key)
    return v if v is not None else cfg("settings.daily_limits_default." + key)


def pause(prof, lo_hi=None):
    """Random human-like delay between actions."""
    lo, hi = lo_hi or prof["limits"].get(
        "delay_seconds_between_actions", cfg("settings.pacing.delay_seconds_between_actions"))
    time.sleep(random.uniform(lo, hi))


def settle(page, key):
    """Wait the configured time (settings.pacing.settle_ms.<key>) after a page action."""
    page.wait_for_timeout(cfg("settings.pacing.settle_ms." + key))


class RunLog:
    """One CSV per run: time, site, job id, title, result, note, link."""

    def __init__(self, site):
        RUNS.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = RUNS / f"{stamp}_{site}.csv"
        self.site = site
        self.counts = {}
        with open(self.path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["time", "site", "job_id", "title", "result", "note", "link"])

    def add(self, job_id, title, result, note="", link=""):
        self.counts[result] = self.counts.get(result, 0) + 1
        RUNS.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([dt.datetime.now().strftime("%H:%M:%S"), self.site,
                                    job_id, title[:80], result, note[:160], link])
        print(f"  [{result}] {title[:60]} {('- ' + note[:70]) if note else ''}")

    def summary(self):
        parts = ", ".join(f"{k}={v}" for k, v in sorted(self.counts.items()))
        return f"{self.site}: {parts or 'nothing done'}   (log: {self.path.name})"


def title_blocked(prof, title):
    t = " " + title.lower() + " "
    for w in prof["preferences"].get("blocked_title_words", []):
        w = w.lower().strip()
        if w and w in t:
            return w
    return None


def title_relevant(prof, title):
    """A job title must share a keyword with the target titles or the resume skills."""
    generic = set(cfg("filters.generic_title_words"))
    keys = set()
    for t in prof["preferences"].get("target_titles", []):
        keys |= {w for w in re.findall(r"[a-z0-9+#]+", t.lower()) if w not in generic}
    for s in prof["candidate"].get("skills_found_in_resume", []):
        if len(s) > 2:
            keys.add(s.lower())
    if keys & set(cfg("filters.relevance_trigger_words")):
        keys |= set(cfg("filters.relevance_extra_words"))
    words = set(re.findall(r"[a-z0-9+#]+", title.lower()))
    low = title.lower()
    return any((k in words) or (" " in k and k in low) for k in keys)


def company_blocked(prof, text):
    t = text.lower()
    for c in prof["preferences"].get("blocked_companies", []):
        c = c.lower().strip()
        if c and c in t:
            return c
    return None


def launch(pw, headless=None):
    b = cfg("settings.browser")
    return pw.chromium.launch_persistent_context(
        str(BROWSER_DIR), channel=(CHROME_CHANNEL_ENV or b["channel"]),
        headless=b["headless"] if headless is None else headless, viewport=b["viewport"])
