"""Optional AI helper. Everything here is OFF unless the person turns it on.

It is used for exactly one thing: a screening question the built-in rules could not answer.
Guards:
- needs a key in .env (JOBBOT_AI_PROVIDER / JOBBOT_AI_MODEL / JOBBOT_AI_API_KEY) AND the
  "use AI helper" tick in the person's profile;
- sends only the question and facts from the profile. Never name, email, phone or company names;
- the reply is accepted only if it is Yes/No, a short number, or exactly one of the listed options.
  Anything else (including "SKIP") means: skip the question, like rules mode does;
- any error means skip. The key is never printed or logged.
"""
import os
import re

import requests

from jobbot import prompts as P
from jobbot.config import cfg
from jobbot.constants import AI_PROVIDERS, AI_SKIP, MODE_AI, MODE_RULES


def _env(name):
    return (os.environ.get(name) or "").strip()


def configured():
    return _env("JOBBOT_AI_PROVIDER").lower() in AI_PROVIDERS and bool(_env("JOBBOT_AI_MODEL")) \
        and bool(_env("JOBBOT_AI_API_KEY"))


def mode(prof):
    """'ai' only when a key is configured AND the person ticked the box. Otherwise 'rules'."""
    return MODE_AI if configured() and (prof.get("ai") or {}).get("enabled") else MODE_RULES


def status(prof):
    """Everything about the mode in one place (used by the UI, terminal and agent tool)."""
    switch = bool((prof.get("ai") or {}).get("enabled"))
    key = configured()
    return {"mode": mode(prof), "switch_on": switch, "key_configured": key,
            "provider": _env("JOBBOT_AI_PROVIDER").lower() or None, "model": _env("JOBBOT_AI_MODEL") or None,
            "ai_does": P.AI_USES, "ai_never": P.AI_NEVER,
            "reason": ("switch ON and key set" if switch and key else
                       "switch ON but no key in .env" if switch else
                       "switch OFF (default)")}


def set_switch(prof, on):
    """Turn the AI switch on or off. Returns the message to show the person."""
    prof.setdefault("ai", {})["enabled"] = bool(on)
    if not on:
        return P.MODE_SET_RULES
    return P.MODE_SET_AI.format(provider=_env("JOBBOT_AI_PROVIDER").lower()) if configured() else P.MODE_SET_AI_NOKEY


def test_connection():
    """Send ONE harmless message (no profile facts) to check key, provider and model. Returns (ok, message)."""
    if not configured():
        return False, P.MODE_TEST_NO_KEY
    reply = _call(P.AI_SYSTEM, P.AI_TEST_USER)
    ok = bool(reply) and "yes" in reply.lower()
    return ok, (P.MODE_TEST_OK.format(provider=_env("JOBBOT_AI_PROVIDER").lower()) if ok else P.MODE_TEST_FAIL)


def mode_line(prof):
    if mode(prof) == MODE_AI:
        return P.MODE_LINE_AI.format(provider=_env("JOBBOT_AI_PROVIDER").lower())
    if (prof.get("ai") or {}).get("enabled"):
        return P.MODE_LINE_AI_OFF_NO_KEY
    return P.MODE_LINE_RULES


def facts_text(prof):
    """Facts the AI may use. Built from the profile only; no personal contact details."""
    c, p, a = prof["candidate"], prof["preferences"], prof.get("answers") or {}
    lines = [f"Total experience: {a.get('total_years', c.get('years_experience_in_resume'))} years"]
    for r in c.get("roles_in_resume", []):
        lines.append(f"Role: {r.get('title')} ({r.get('start')} to {r.get('end')})")
    sy = a.get("skill_years") or {}
    if sy:
        lines.append("Years per skill: " + ", ".join(f"{k} {v}" for k, v in sy.items()))
    lines.append("Skills in resume: " + ", ".join(c.get("skills_found_in_resume", [])))
    for label, key in (("Current CTC (LPA)", "current_ctc_lpa"), ("Expected CTC (LPA)", "expected_ctc_lpa"),
                       ("Notice period (days)", "notice_period_days"), ("Current city", "current_city")):
        if p.get(key) not in (None, ""):
            lines.append(f"{label}: {p[key]}")
    for label, key in (("Willing to relocate to", "relocate_cities"), ("Preferred job locations", "locations")):
        if p.get(key):
            lines.append(f"{label}: " + ", ".join(p[key]))
    for rule in a.get("rules") or []:
        lines.append(f"Candidate's own answer when the question matches '{rule['match']}': {rule['answer']}")
    return "\n".join(lines)


def _call(system, user):
    """One request to the person's own AI service. Returns the reply text or None."""
    s = cfg("settings.ai")
    provider, model, key = _env("JOBBOT_AI_PROVIDER").lower(), _env("JOBBOT_AI_MODEL"), _env("JOBBOT_AI_API_KEY")
    try:
        if provider == "anthropic":
            r = requests.post(
                s["anthropic_url"], timeout=s["timeout_seconds"],
                headers={"x-api-key": key, "anthropic-version": s["anthropic_version"]},
                json={"model": model, "max_tokens": s["max_tokens"], "system": system,
                      "messages": [{"role": "user", "content": user}]})
            r.raise_for_status()
            return r.json()["content"][0]["text"]
        base = (_env("JOBBOT_AI_BASE_URL") or s["openai_base_url"]).rstrip("/")
        r = requests.post(
            base + "/chat/completions", timeout=s["timeout_seconds"],
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "max_tokens": s["max_tokens"],
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception:                      # network, quota, bad key...: skip, never crash a run
        return None


def validate(reply, options=None):
    """Accept only a safe, short answer. Returns the answer or None (= skip)."""
    if not reply:
        return None
    text = reply.strip().strip('"\'`.').strip()
    if not text or text.upper().startswith(AI_SKIP):
        return None
    if options:
        for o in options:
            if re.sub(r"\s+", " ", o).strip().lower() == re.sub(r"\s+", " ", text).lower():
                return o
        return None
    if re.fullmatch(r"(?i)yes|no", text):
        return text.capitalize()
    if re.fullmatch(r"\d{1,3}(\.\d+)?", text) and len(text) <= cfg("settings.ai.max_text_answer_chars"):
        return text
    return None


class Helper:
    """Asks the AI one question at a time and remembers the answers for this run."""

    def __init__(self, prof):
        self.facts = facts_text(prof)
        self.seen = {}

    def answer(self, question, options=None):
        key = (question, tuple(options or ()))
        if key in self.seen:
            return self.seen[key]
        opts = P.AI_OPTIONS.format(options=" | ".join(options)) if options else ""
        reply = _call(P.AI_SYSTEM, P.AI_USER.format(facts=self.facts, question=question, options=opts))
        self.seen[key] = validate(reply, options)
        return self.seen[key]
