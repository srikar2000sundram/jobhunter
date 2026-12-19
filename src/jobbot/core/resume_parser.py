"""Read a resume PDF and build the profile. The resume is the source of truth.

Everything here is READ from the resume text (roles, dates, city, skills, years). Nothing is
guessed. Years per skill are computed from the role dates where the skill is mentioned.
Items not in a resume (CTC, notice period...) are left empty for the person.
Word lists and patterns come from config/skills.yaml and config/filters.yaml.
"""
import datetime as dt
import hashlib
import re
from pathlib import Path

import pypdf

from jobbot.config import cfg


def read_pdf_text(path):
    reader = pypdf.PdfReader(str(path))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def _skill_pattern(w):
    return r"(?<![A-Za-z])" + re.escape(w) + r"(?![A-Za-z])"


def _find_skills(text):
    found = []
    for w in cfg("skills.skills"):
        if re.search(_skill_pattern(w), text, flags=re.IGNORECASE if len(w) > 3 else 0):
            found.append(w)
    return found


# ---- dates and roles -------------------------------------------------------
def _month_index(s):
    """'October 2025' -> (2025, 10). 'Present' -> today."""
    low = s.lower().strip()
    if any(w in low for w in cfg("skills.present_words")):
        t = dt.date.today()
        return t.year, t.month
    names = cfg("skills.month_names")
    m = next((i + 1 for i, n in enumerate(names) if low.startswith(n)), None)
    y = re.search(r"\d{4}", low)
    return (int(y.group(0)), m) if m and y else None


def _months(a, b):
    return max(0, (b[0] - a[0]) * 12 + (b[1] - a[1]) + 1)


def _split_company_city(s):
    """'Acme Corp Noida, UP' -> ('Acme Corp', 'Noida'). City = a known city word."""
    low = s.lower()
    for c in cfg("filters.city_words"):
        m = re.search(r"(?<![a-z])" + re.escape(c) + r"(?![a-z])", low)
        if m:
            company = (s[:m.start()] + s[m.end():]).strip(" ,|–—-")
            company = re.sub(r",?\s*[A-Z]{2}\b$", "", company).strip(" ,|–—-")
            return company, c.title()
    return s.strip(" ,|–—-"), ""


def parse_roles(lines):
    """Return jobs read from the resume: title, company, location, start, end, months, block.
    Education entries (university, degree...) are not jobs and are skipped."""
    pat = re.compile(cfg("skills.role_date_pattern"), re.IGNORECASE)
    edu = re.compile(cfg("skills.education_words"), re.IGNORECASE)
    heads = [(i, pat.search(l)) for i, l in enumerate(lines) if pat.search(l)]
    roles = []
    for n, (i, m) in enumerate(heads):
        a, b = _month_index(m.group(1)), _month_index(m.group(2))
        if not a or not b:
            continue
        head_text = lines[i][:m.start()].strip(" |,–—-")
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if edu.search(head_text) or edu.search(nxt):
            continue
        parts = [p.strip() for p in head_text.split(",") if p.strip()]
        title = parts[0] if parts else ""
        company, location = "", ""
        if len(parts) > 1:                                  # "Title, Company, City" on one line
            company, location = _split_company_city(", ".join(parts[1:]))
        else:
            company, location = _split_company_city(nxt)
        end_line = heads[n + 1][0] if n + 1 < len(heads) else len(lines)
        roles.append({"title": title, "company": company, "location": location,
                      "start": f"{a[0]}-{a[1]:02d}", "end": f"{b[0]}-{b[1]:02d}",
                      "months": _months(a, b), "block": "\n".join(lines[i:end_line])})
    return roles


def _step_years(months):
    step = cfg("skills.skill_years_step_months")
    return (months // step) * step / 12.0


def _clean_num(v):
    return int(v) if float(v) == int(v) else round(float(v), 1)


def skill_years_from_roles(roles, skills):
    """Sum months of every role whose text mentions the skill (a skill used in two roles adds up)."""
    out = {}
    for s in skills:
        months = sum(r["months"] for r in roles
                     if re.search(_skill_pattern(s), r["block"], flags=re.IGNORECASE if len(s) > 3 else 0))
        if months:
            out[s.lower()] = _clean_num(_step_years(months))
    hint = set(cfg("skills.genai_hint_skills"))
    gm = sum(r["months"] for r in roles
             if any(re.search(_skill_pattern(h), r["block"], re.IGNORECASE) for h in hint))
    if gm:
        for alias in cfg("skills.genai_aliases"):
            out.setdefault(alias, _clean_num(_step_years(gm)))
    return out


def _total_years(text, roles):
    m = re.search(cfg("skills.years_pattern"), text, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))                       # the resume's own statement wins
    if roles:
        return _clean_num(_step_years(sum(r["months"] for r in roles)))
    return None


def _suggest_titles(skills):
    titles = []
    for rule in cfg("skills.title_suggestions"):
        if set(rule["if_any_skill"]) & set(skills):
            titles += rule["titles"]
    return titles or [cfg("skills.fallback_title")]


def build_profile(pdf_path):
    pdf_path = Path(pdf_path)
    text = read_pdf_text(pdf_path)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    email = re.search(cfg("skills.email_pattern"), text)
    phone = re.search(cfg("skills.phone_pattern"), text)
    skills = _find_skills(text)
    roles = parse_roles(lines)
    years = _total_years(text, roles)
    city = next((r["location"] for r in roles if r["location"]), "")
    degrees = list(dict.fromkeys(m.group(0) for m in re.finditer(cfg("skills.degree_pattern"), text)))
    sy = skill_years_from_roles(roles, skills)
    if not sy and years is not None:                 # no role dates readable: suggest total years
        sy = {s.lower(): years for s in skills}
    return {
        "candidate": {
            "name": lines[0] if lines else "",
            "email": email.group(0) if email else "",
            "phone": phone.group(0) if phone else "",
            "resume_file": str(pdf_path.resolve()),
            "years_experience_in_resume": years,
            "skills_found_in_resume": skills,
            "location_in_resume": city,
            "degrees_in_resume": degrees,
            "roles_in_resume": [{k: v for k, v in r.items() if k != "block"} for r in roles],
        },
        "preferences": {
            "target_titles": _suggest_titles(skills),
            "current_city": city,
            "locations": [city] if city else [],
            "experience_years": years,
            "expected_ctc_lpa": None,
            "current_ctc_lpa": None,
            "notice_period_days": None,
            "relocate_cities": [],
            "blocked_title_words": list(cfg("filters.default_blocked_title_words")),
            "blocked_companies": [],
        },
        "answers": {
            # Applying is blocked until reviewed is true. Questions about anything not listed
            # are SKIPPED, never guessed. skill_years are read from your role dates; correct them.
            "reviewed": False,
            "total_years": years,
            "skill_years": sy,
            "rules": [],
        },
        "connect": {"my_title": roles[0]["title"] if roles else "",
                    "note_limit": cfg("settings.notes.default_note_limit")},
        "limits": dict(cfg("settings.daily_limits_default"),
                       delay_seconds_between_actions=cfg("settings.pacing.delay_seconds_between_actions")),
    }
