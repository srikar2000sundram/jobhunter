"""Answer screening questions ONLY from the profile. Unknown means None (skip).
Rules first; an optional AI helper (core/ai.py) is asked only about what the rules cannot answer.

Hard rule: never answer ID numbers, date of birth, passwords or bank details
(pattern in config/filters.yaml > never_answer_pattern).
"""
import re

from jobbot import prompts as P
from jobbot.config import cfg
from jobbot.constants import MODE_AI
from jobbot.core import ai

YES, NO = "Yes", "No"


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("*", "")).strip().lower()


def _qp(name):
    return cfg("filters.question_patterns." + name)


class Answers:
    def __init__(self, prof):
        self.prof = prof
        self.c = prof["candidate"]
        self.p = prof["preferences"]
        self.a = prof.get("answers") or {}
        self.skills = [s.lower() for s in self.c.get("skills_found_in_resume", [])]
        self.never = re.compile(cfg("filters.never_answer_pattern"), re.I)
        self.cities = set(cfg("filters.city_words"))
        # Optional AI helper: only when a key is set AND the person ticked it. Otherwise None.
        self.helper = ai.Helper(prof) if ai.mode(prof) == MODE_AI else None

    def core(self, question):
        """Returns 'Yes'/'No'/a number as text/None."""
        q = _norm(question)
        if not q or self.never.search(q):
            return None
        for r in self.a.get("rules", []) or []:           # the person's own rules win
            if re.search(r["match"], q, re.I):
                return str(r["answer"])
        if re.search(_qp("ctc"), q):
            expected = bool(re.search(_qp("expected"), q))
            v = self.p.get("expected_ctc_lpa" if expected else "current_ctc_lpa")
            if v is None:
                return None
            if re.search(_qp("lakh_unit"), q):
                return _num(v)
            return str(int(float(v) * 100000))
        if re.search(_qp("notice"), q):
            d = self.p.get("notice_period_days")
            return None if d is None else str(d)
        if re.search(_qp("years"), q) and not re.search(_qp("yes_no_start"), q):
            return self._years(q)
        return self._yes_no(q)

    def _years(self, q):
        sy = {k.lower(): v for k, v in (self.a.get("skill_years") or {}).items()}
        if re.search(_qp("total_years"), q) and self.a.get("total_years") is not None:
            return _num(self.a["total_years"])
        for k in sorted(sy, key=len, reverse=True):       # longest matching skill wins
            if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", q):
                return _num(sy[k])
        return None

    def _yes_no(self, q):
        ok_cities = [c.lower() for c in (self.p.get("relocate_cities") or [])] + \
                    [c.lower() for c in (self.p.get("locations") or [])]
        if re.search(_qp("relocate"), q):
            mentioned = [c for c in re.findall(r"[a-z]+", q) if c in self.cities or c in ok_cities]
            return YES if mentioned and all(c in ok_cities for c in mentioned) else None
        cur = (self.p.get("current_city") or "").lower()
        if re.search(_qp("living"), q):
            cities = [c for c in re.findall(r"[a-z]+", q) if c in self.cities]
            if not cur or not cities:
                return None
            return YES if cur in cities else NO
        if re.search(_qp("hands_on"), q):
            for s in self.skills:
                if len(s) > 2 and re.search(r"(?<![a-z])" + re.escape(s) + r"(?![a-z])", q):
                    return YES
        return None

    def _blocked(self, question):
        q = _norm(question)
        return not q or bool(self.never.search(q))

    def _ask_ai(self, question, options=None):
        """Only for questions the rules could not answer, never for the never-answer list."""
        if not self.helper or self._blocked(question):
            return None
        ans = self.helper.answer(question, options)
        if ans:
            print(P.AI_USED_LINE.format(question=question[:80], answer=ans), flush=True)
        return ans

    def for_text(self, question):
        ans = self.core(question)
        return ans if ans is not None else self._ask_ai(question)

    def for_choice(self, question, options):
        """Return the exact option text to click, or None."""
        opts = [o for o in options if o.strip()]
        ans = self.core(question)
        if ans is None:
            return self._ask_ai(question, opts)
        low = [_norm(o) for o in opts]
        a = _norm(ans)
        for o, l in zip(opts, low):
            if l == a:
                return o
        for o, l in zip(opts, low):
            if l.startswith(a):
                return o
        if re.fullmatch(r"\d+", a):
            n = int(a)
            if re.search(_qp("notice"), _norm(question)):
                return _pick_notice(opts, n)
            for o, l in zip(opts, low):
                if re.search(r"(?<!\d)" + a + r"(?!\d)", l):
                    return o
        return None


def _num(v):
    f = float(v)
    return str(int(f)) if f == int(f) else str(f)


_UNIT_DAYS = {"day": 1, "week": 7, "month": 30}


def _pick_notice(opts, days):
    """Smallest option whose limit is >= our notice period."""
    best, best_n = None, None
    for o in opts:
        l = o.lower()
        m = re.search(r"(\d+)\s*(day|week|month)", l)
        if "immediate" in l:
            n = 0
        elif m:
            n = int(m.group(1)) * _UNIT_DAYS[m.group(2)]
        else:
            continue
        if n >= days and (best_n is None or n < best_n):
            best, best_n = o, n
    return best
