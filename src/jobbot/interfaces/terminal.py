"""jobbot: terminal app for job applying.  Run:  python jobbot.py

1. Put your resume PDF in the `resume` folder.
2. Start the app. It scans the resume and shows a menu.
3. Pick options (or type commands). Type `help` for the list.

Passwords are never asked or stored. You sign in yourself in the browser window.
"""
import cmd
import csv
import re
from pathlib import Path

import yaml

from jobbot.core import common
from jobbot.core.common import load_profile, save_profile
from jobbot.core import profile_store
from jobbot.config import cfg

from jobbot import prompts as P
from jobbot.core import ai
from jobbot.constants import APPLY_TARGETS, SITES as SITE_NAMES, TODO_STATUSES
from jobbot.paths import PROFILE, RESUME_DIR, RUNS

SITES = {s: cfg(f"sites.{s}.login_url") for s in SITE_NAMES}   # config/sites.yaml
MENU = P.MENU



def ask(text, default=""):
    v = input(f"  {text}" + (f" [{default}]" if default != "" else "") + ": ").strip()
    return v or default


def ask_list(text, current):
    v = ask(text + " (comma separated)", ", ".join(current or []))
    return [x.strip() for x in v.split(",") if x.strip()]


def ask_num(text, current):
    v = ask(text, "" if current is None else str(current))
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return current


class JobBot(cmd.Cmd):
    intro = P.INTRO
    prompt = P.PROMPT

    def preloop(self):
        RESUME_DIR.mkdir(parents=True, exist_ok=True)
        RUNS.mkdir(parents=True, exist_ok=True)
        prof, rescanned = profile_store.ensure_fresh()     # new/changed resume => re-read it
        if prof is None:
            print(P.NO_RESUME.format(folder=RESUME_DIR))
        else:
            if rescanned:
                print(P.RESUME_REREAD)
            c = prof["candidate"]
            print(f"\nProfile loaded: {c['name']}, {c['years_experience_in_resume']} yrs, "
                  f"{len(c['skills_found_in_resume'])} skills.")
        print(MENU)

    # ---- numbered menu --------------------------------------------------
    def default(self, line):
        m = {"1": self.do_scan, "2": self.do_setup, "3": self._login_menu,
             "4": lambda a: self.do_apply("naukri"), "5": lambda a: self.do_apply("linkedin"),
             "6": lambda a: self.do_apply("both"), "7": lambda a: self.do_apply("connect"),
             "8": lambda a: self.do_apply("message"),
             "9": lambda a: self.do_apply("both connect message dry"), "0": self.do_exit}
        f = m.get(line.strip())
        if f:
            return f("")
        print(P.UNKNOWN_COMMAND)

    def do_menu(self, arg):
        """menu   Show the menu."""
        print(MENU)

    # ---- resume + profile ----------------------------------------------
    def do_scan(self, arg):
        """scan   Read the PDF in the resume folder and build profile.yaml."""
        pdfs = sorted(RESUME_DIR.glob("*.pdf"))
        if not pdfs:
            print(P.NO_PDF.format(folder=RESUME_DIR))
            return
        pdf = pdfs[0]
        if len(pdfs) > 1:
            for i, p in enumerate(pdfs, 1):
                print(f"  {i}. {p.name}")
            n = ask(P.WHICH_RESUME, "1")
            pdf = pdfs[int(n) - 1] if n.isdigit() and 1 <= int(n) <= len(pdfs) else pdfs[0]
        prof = profile_store.scan(pdf, load_profile())     # keeps anything you edited yourself
        save_profile(prof)
        c = prof["candidate"]
        print(f"Scanned {pdf.name}: {c['name']}, {c['years_experience_in_resume']} years, city {c['location_in_resume']}")
        for r in c["roles_in_resume"]:
            print(f"  role: {r['title']} | {r['company']} | {r['location']} | {r['start']} to {r['end']}")
        print("Skills found: " + ", ".join(c["skills_found_in_resume"]))
        print("Suggested job titles: " + ", ".join(prof["preferences"]["target_titles"]))
        print(f"Your own edits kept: {len(prof['meta']['edited'])}. Next: choose 2 (setup).")

    def do_setup(self, arg):
        """setup   Answer a few questions; saved into profile.yaml."""
        prof = load_profile()
        if not prof:
            print(P.NO_PROFILE)
            return
        p, a = prof["preferences"], prof["answers"]
        print(P.SETUP_HELP)
        p["target_titles"] = ask_list(P.ASK_TITLES, p["target_titles"])
        p["current_city"] = ask(P.ASK_CITY, p.get("current_city", ""))
        p["locations"] = ask_list(P.ASK_LOCATIONS, p["locations"])
        p["experience_years"] = ask_num(P.ASK_EXPERIENCE, p["experience_years"])
        p["current_ctc_lpa"] = ask_num(P.ASK_CURRENT_CTC, p["current_ctc_lpa"])
        p["expected_ctc_lpa"] = ask_num(P.ASK_EXPECTED_CTC, p["expected_ctc_lpa"])
        p["notice_period_days"] = ask_num(P.ASK_NOTICE, p["notice_period_days"])
        p["relocate_cities"] = ask_list(P.ASK_RELOCATE, p["relocate_cities"])
        cc = prof.setdefault("connect", {"my_title": "", "note_limit": cfg("settings.notes.default_note_limit")})
        cc["my_title"] = ask(P.ASK_MY_TITLE, cc.get("my_title", ""))
        cc["note_limit"] = ask_num(P.ASK_NOTE_LIMIT, cc.get("note_limit"))
        p["blocked_title_words"] = ask_list(P.ASK_BLOCKED_WORDS, p["blocked_title_words"])
        p["blocked_companies"] = ask_list(P.ASK_BLOCKED_COMPANIES, p["blocked_companies"])
        print(P.SETUP_SKILLS_1)
        print(P.SETUP_SKILLS_2)
        print(P.SETUP_SKILLS_3)
        for k in sorted(set(a["skill_years"]) | {s.lower() for s in prof["candidate"]["skills_found_in_resume"]}):
            v = ask_num(f"Years of {k}", a["skill_years"].get(k))
            if v is None:
                a["skill_years"].pop(k, None)
            else:
                a["skill_years"][k] = v
        a["reviewed"] = ask(P.SETUP_REVIEWED, "no").lower() == "yes"
        profile_store.save(prof)                      # records what you changed vs the resume
        print("Saved. For special rules (like face-to-face interview = No) edit profile.yaml > answers > rules.")

    def do_profile(self, arg):
        """profile   Show the profile and what is missing."""
        prof = load_profile()
        if not prof:
            print(P.NO_PROFILE)
            return
        print(yaml.safe_dump(prof, sort_keys=False, allow_unicode=True))
        miss = self._missing(prof)
        print("MISSING: " + ", ".join(miss) if miss else "Profile looks complete.")

    def _missing(self, prof):
        p, a, miss = prof["preferences"], prof["answers"], []
        for key in ("locations", "expected_ctc_lpa", "current_ctc_lpa", "notice_period_days",
                    "current_city"):
            if p.get(key) in (None, [], ""):
                miss.append(key)
        if any("FILL ME" in t for t in p["target_titles"]):
            miss.append("target_titles")
        if not a.get("reviewed"):
            miss.append("answers.reviewed (apply is blocked until true)")
        return miss

    # ---- sign in -------------------------------------------------------
    def _login_menu(self, arg):
        self.do_login(ask("Which site? naukri / linkedin", "naukri"))

    def do_login(self, arg):
        """login naukri|linkedin   Open a browser; you sign in yourself, then press Enter."""
        site = arg.strip().lower()
        if site not in SITES:
            print("Use: login naukri   or   login linkedin")
            return
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            ctx = common.launch(pw)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(SITES[site])
            input(f"Sign in to {site} in the window (OTP/captcha yourself), then press Enter here... ")
            ctx.close()
        print("Session saved.")

    # ---- apply ---------------------------------------------------------
    def do_apply(self, arg):
        """apply naukri|linkedin|both [limit=N] [dry]   Run the apply steps."""
        words = arg.split()
        sites = [w for w in words if w in APPLY_TARGETS]
        dry = "dry" in words
        m = re.search(r"limit=(\d+)", arg)
        limit = int(m.group(1)) if m else None
        if not sites:
            print("Use: apply naukri | apply linkedin | apply both   (add: limit=10  dry)")
            return
        prof = load_profile()
        if not prof:
            print(P.NO_PROFILE)
            return
        if not prof["answers"].get("reviewed") and not dry:
            print("Blocked: answers.reviewed is false. Run setup (2) and confirm your answers are true.")
            return
        for k in ("locations", "notice_period_days"):
            if prof["preferences"].get(k) in (None, []):
                print(f"Note: '{k}' is empty; questions about it will be skipped.")
        print(ai.mode_line(prof))
        which = ["naukri", "linkedin"] if "both" in sites else [s for s in sites if s != "both"]
        for extra in ("connect", "message"):
            if extra in sites and extra not in which:
                which.append(extra)
        from playwright.sync_api import sync_playwright
        from jobbot.sites import connect
        from jobbot.sites import linkedin
        from jobbot.sites import message
        from jobbot.sites import naukri
        mods = {"naukri": naukri, "linkedin": linkedin, "connect": connect, "message": message}
        with sync_playwright() as pw:
            ctx = common.launch(pw)
            try:
                for s in which:
                    print(f"\n== {s} {'(dry run) ' if dry else ''}==")
                    log = mods[s].run(ctx, prof, limit=limit, dry=dry)
                    print(log.summary())
            except KeyboardInterrupt:
                print("\nStopped by you.")
            finally:
                ctx.close()

    def do_mode(self, arg):
        """mode [rules|ai|test]   Show or switch the answer mode (rules only, or your own AI service)."""
        prof = load_profile()
        if not prof:
            print(P.MODE_NO_PROFILE)
            return
        w = arg.strip().lower()
        if w in ("rules", "ai"):
            print(ai.set_switch(prof, w == "ai"))
            profile_store.save(prof)
        elif w == "test":
            print(ai.test_connection()[1])
        elif w:
            print(P.MODE_USAGE)
        s = ai.status(prof)
        print(f"Mode: {s['mode'].upper()}  ({s['reason']}; provider {s['provider']}, model {s['model']})")

    def do_todo(self, arg):
        """todo | todo open N | todo done N | todo skip N | todo all   Company-site-only jobs to apply yourself."""
        from jobbot.services import tracker
        w = arg.split()
        if not w:
            tracker.show("todo")
        elif w[0] == "all":
            tracker.show("done")
        elif w[0] in ("open", *TODO_STATUSES[1:]) and len(w) == 2 and w[1].isdigit():
            (tracker.open_job if w[0] == "open" else lambda n: tracker.mark(n, w[0]))(int(w[1]))
        else:
            print("Use: todo   |   todo open N   |   todo done N   |   todo skip N")

    def do_report(self, arg):
        """report   Show the latest run log."""
        files = sorted(RUNS.glob("*.csv")) if RUNS.exists() else []
        if not files:
            print("No runs yet.")
            return
        with open(files[-1], newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        print(files[-1].name, "-", len(rows), "rows")
        for r in rows[-25:]:
            print(f"  {r['time']} [{r['result']}] {r['title']} {r['note']}")

    def do_exit(self, arg):
        """exit   Quit."""
        return True

    do_quit = do_exit
    do_EOF = do_exit

    def emptyline(self):
        pass


def main():
    JobBot().cmdloop()


if __name__ == "__main__":
    main()
