"""Keeps the profile resume-driven, and remembers what the person changed.

profile["meta"] = {
   resume_hash: hash of the PDF last scanned,
   baseline:    {field: value read from the resume},
   edited:      [fields the person changed]        # never overwritten by a re-scan
}
Resume-derived fields (the "baseline"): target titles, current city, job locations,
years of experience, total years, years per skill, title in notes.
Everything else (CTC, notice period, relocation cities, answers rules...) is the person's input.
"""
import copy

from jobbot.core import common
from jobbot.core.resume_parser import build_profile, file_hash

SCALARS = ["preferences.target_titles", "preferences.current_city", "preferences.locations",
           "preferences.experience_years", "answers.total_years", "connect.my_title"]
SKILL_PREFIX = "answers.skill_years."


def baseline_of(prof):
    b = {k: _get(prof, k) for k in SCALARS}
    for s, v in (prof["answers"].get("skill_years") or {}).items():
        b[SKILL_PREFIX + s] = v
    return b


def _get(p, key):
    if key.startswith(SKILL_PREFIX):
        return (p["answers"].get("skill_years") or {}).get(key[len(SKILL_PREFIX):])
    a, b = key.split(".")
    return (p.get(a) or {}).get(b)


def _set(p, key, val):
    if key.startswith(SKILL_PREFIX):
        d = p["answers"].setdefault("skill_years", {})
        if val is None:
            d.pop(key[len(SKILL_PREFIX):], None)
        else:
            d[key[len(SKILL_PREFIX):]] = val
        return
    a, b = key.split(".")
    p.setdefault(a, {})[b] = val


def latest_pdf():
    pdfs = sorted(common.RESUME_DIR.glob("*.pdf"), key=lambda f: f.stat().st_mtime) \
        if common.RESUME_DIR.exists() else []
    return pdfs[-1] if pdfs else None


def scan(pdf, old=None):
    """Read the resume. Resume-derived fields update unless the person edited them."""
    parsed = build_profile(pdf)
    new_base = baseline_of(parsed)
    h = file_hash(pdf)
    if old is None:
        parsed["meta"] = {"resume_hash": h, "baseline": new_base, "edited": []}
        return parsed
    meta = old.get("meta")
    if not meta:                                  # profile made before tracking existed
        meta = {"baseline": new_base, "edited": []}
        for k in set(new_base) | set(baseline_of(old)):
            if _get(old, k) != new_base.get(k) and _get(old, k) is not None:
                meta["edited"].append(k)
    edited = set(meta.get("edited", []))
    out = copy.deepcopy(old)
    out["candidate"] = parsed["candidate"]
    for k, v in new_base.items():
        if k not in edited:
            _set(out, k, v)
    for k in list(baseline_of(out)):              # skills no longer in the resume (and not edited)
        if k.startswith(SKILL_PREFIX) and k not in new_base and k not in edited:
            _set(out, k, None)
    out["meta"] = {"resume_hash": h, "baseline": new_base, "edited": sorted(edited)}
    return out


def mark_edits(prof):
    """Compare current values with the resume baseline; record what the person changed."""
    meta = prof.setdefault("meta", {"resume_hash": "", "baseline": {}, "edited": []})
    base = meta.get("baseline", {})
    cur = baseline_of(prof)
    edited = {k for k in set(base) | set(cur) if cur.get(k) != base.get(k)}
    meta["edited"] = sorted(edited)
    return prof


def save(prof):
    common.save_profile(mark_edits(prof))


def reset_field(prof, key):
    """Put one field back to what the resume says."""
    base = prof["meta"]["baseline"]
    _set(prof, key, base.get(key))
    return mark_edits(prof)


def ensure_fresh():
    """If a newer/different resume PDF is in the folder, re-scan it (keeping the person's edits)."""
    pdf = latest_pdf()
    old = common.load_profile()
    if not pdf:
        return old, False
    if old and (old.get("meta") or {}).get("resume_hash") == file_hash(pdf):
        return old, False
    prof = scan(pdf, old)
    common.save_profile(prof)
    return prof, True
