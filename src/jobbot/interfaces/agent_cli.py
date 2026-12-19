"""Command line for AI coding agents (Claude Code and similar). Output is JSON so an agent can read it.

  jobbot-agent status                      what exists, what is missing, what to ask the person
  jobbot-agent scan                        read the newest resume in data/resume (keeps the person's edits)
  jobbot-agent set <field> <value>         save one value the person told you (see AGENT_SETTABLE)
  jobbot-agent set answers.skill_years.<skill> <years>
  jobbot-agent mode [rules|ai|test] [--user-confirmed]
                                           show/switch the answer mode (ai needs --user-confirmed), or test the AI key
  jobbot-agent confirm answers|headline --user-confirmed
                                           only after the person plainly said yes in chat

To run the actual steps use:  jobbot-run apply naukri dry   (see CLAUDE.md for the full list)
"""
import argparse
import json
import sys

from jobbot import prompts as P
from jobbot.constants import AGENT_CONFIRMS, AGENT_SETTABLE, SKILL_FIELD_PREFIX
from jobbot.core import ai, common, profile_store
from jobbot.paths import BROWSER_DIR, RESUME_DIR


def out(obj, code=0):
    print(json.dumps(obj, indent=1, ensure_ascii=False))
    sys.exit(code)


def _get(p, key):
    a, b = key.split(".")
    return (p.get(a) or {}).get(b)


def status():
    pdfs = sorted(f.name for f in RESUME_DIR.glob("*.pdf")) if RESUME_DIR.exists() else []
    prof, rescanned = profile_store.ensure_fresh() if pdfs else (common.load_profile(), False)
    res = {"resume_folder": str(RESUME_DIR), "resume_files": pdfs, "profile_exists": bool(prof),
           "signed_in_session_saved": BROWSER_DIR.exists()}
    if not pdfs:
        res["next"] = P.AGENT_NO_RESUME.format(folder=RESUME_DIR)
        out(res)
    if prof:
        miss = [{"field": k, "ask": q} for k, q in P.MISSING_QUESTIONS.items()
                if _get(prof, k) in (None, "", [])]
        c = prof["candidate"]
        res.update(
            resume_rescanned=rescanned, name=c["name"], years_in_resume=c["years_experience_in_resume"],
            roles=[f"{r['title']} ({r['start']} to {r['end']})" for r in c["roles_in_resume"]],
            skills=c["skills_found_in_resume"], missing=miss,
            answers_confirmed=bool(prof["answers"].get("reviewed")),
            headline_approved=bool((prof.get("refresh") or {}).get("approved")),
            mode=ai.status(prof),
            ready_for_real_run=not miss and bool(prof["answers"].get("reviewed")),
            ready_for_dry_run=True)
    out(res)


def scan():
    pdf = profile_store.latest_pdf()
    if not pdf:
        out({"error": P.AGENT_NO_RESUME.format(folder=RESUME_DIR)}, 1)
    prof = profile_store.scan(pdf, common.load_profile())
    common.save_profile(prof)
    c = prof["candidate"]
    out({"resume": pdf.name, "name": c["name"], "years": c["years_experience_in_resume"],
         "city": c["location_in_resume"], "roles": c["roles_in_resume"],
         "skills": c["skills_found_in_resume"], "skill_years_from_dates": prof["answers"]["skill_years"],
         "note": "Years per skill are a minimum counted from role dates. Ask the person before raising any."})


def _convert(kind, raw):
    if kind == "num":
        f = float(raw)
        return int(f) if f == int(f) else f
    if kind == "list":
        return [x.strip() for x in raw.split(",") if x.strip()]
    if kind == "bool":
        return raw.strip().lower() in ("1", "true", "yes", "on")
    return raw.strip()


def set_value(field, raw):
    prof = common.load_profile()
    if not prof:
        out({"error": "No profile yet. Run: jobbot-agent scan"}, 1)
    if field.startswith(SKILL_FIELD_PREFIX):
        prof["answers"].setdefault("skill_years", {})[field[len(SKILL_FIELD_PREFIX):].lower()] = _convert("num", raw)
    elif field in AGENT_SETTABLE:
        sec, key = field.split(".")
        prof.setdefault(sec, {})[key] = _convert(AGENT_SETTABLE[field], raw)
    else:
        out({"error": f"Not allowed: {field}", "allowed": sorted(AGENT_SETTABLE) + [SKILL_FIELD_PREFIX + "<skill>"]}, 1)
    profile_store.save(prof)
    out({"saved": field})


def confirm(what, user_confirmed):
    if not user_confirmed:
        out({"error": P.AGENT_NEED_FLAG}, 1)
    prof = common.load_profile()
    sec, key = AGENT_CONFIRMS[what].split(".")
    if what == "headline" and not (prof.get("refresh") or {}).get("headline_b"):
        out({"error": "Set refresh.headline_b first."}, 1)
    prof.setdefault(sec, {})[key] = True
    profile_store.save(prof)
    out({"confirmed": what})


def mode(what, user_confirmed):
    prof = common.load_profile()
    if not prof:
        out({"error": P.MODE_NO_PROFILE}, 1)
    if what == "test":
        ok, msg = ai.test_connection()
        out({"ok": ok, "message": msg}, 0 if ok else 1)
    if what in ("ai", "rules"):
        if what == "ai" and not user_confirmed:
            out({"error": P.AGENT_NEED_FLAG + " AI mode sends question text and profile facts to the person's AI provider."}, 1)
        msg = ai.set_switch(prof, what == "ai")
        profile_store.save(prof)
        out({"message": msg, **ai.status(prof)})
    out(ai.status(prof))


def main():
    ap = argparse.ArgumentParser(prog="jobbot-agent", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("scan")
    s = sub.add_parser("set")
    s.add_argument("field")
    s.add_argument("value")
    m = sub.add_parser("mode")
    m.add_argument("what", nargs="?", choices=["rules", "ai", "test"])
    m.add_argument("--user-confirmed", action="store_true")
    c = sub.add_parser("confirm")
    c.add_argument("what", choices=sorted(AGENT_CONFIRMS))
    c.add_argument("--user-confirmed", action="store_true")
    a = ap.parse_args()
    {"status": status, "scan": scan,
     "set": lambda: set_value(a.field, a.value),
     "mode": lambda: mode(a.what, a.user_confirmed),
     "confirm": lambda: confirm(a.what, a.user_confirmed)}[a.cmd]()


if __name__ == "__main__":
    main()
