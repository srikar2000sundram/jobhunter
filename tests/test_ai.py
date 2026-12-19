import pytest

from jobbot.core import ai
from jobbot.core.answers import Answers


def test_rules_mode_by_default(prof, monkeypatch):
    monkeypatch.delenv("JOBBOT_AI_API_KEY", raising=False)
    prof["ai"] = {"enabled": True}                    # ticked but no key -> still rules
    assert ai.mode(prof) == "rules"
    assert Answers(prof).helper is None


def _on(prof, monkeypatch, reply):
    for k, v in (("JOBBOT_AI_PROVIDER", "anthropic"), ("JOBBOT_AI_MODEL", "m"), ("JOBBOT_AI_API_KEY", "k")):
        monkeypatch.setenv(k, v)
    prof["ai"] = {"enabled": True}
    monkeypatch.setattr(ai, "_call", lambda system, user: reply)
    return Answers(prof)


def test_ai_only_for_unanswered(prof, monkeypatch):
    a = _on(prof, monkeypatch, "Yes")
    assert a.for_text("What is your expected CTC (in LPA)?") == "24"        # rules still win
    assert a.for_text("Are you open to weekend support?") == "Yes"          # rules gave up -> AI


def test_ai_never_for_blocked_questions(prof, monkeypatch):
    a = _on(prof, monkeypatch, "Yes")
    assert a.for_text("Enter your PAN number") is None


def test_ai_reply_must_be_safe(prof, monkeypatch):
    assert _on(prof, monkeypatch, "SKIP").for_text("Open to weekend support?") is None
    assert _on(prof, monkeypatch, "I think maybe yes because...").for_text("Open to weekend support?") is None
    a = _on(prof, monkeypatch, "Hybrid")
    assert a.for_choice("Work mode?", ["Remote", "Hybrid"]) == "Hybrid"
    assert _on(prof, monkeypatch, "Onsite").for_choice("Work mode?", ["Remote", "Hybrid"]) is None


def test_facts_contain_no_contact_details(prof):
    prof["candidate"]["email"] = "a@b.com"
    prof["candidate"]["phone"] = "123"
    f = ai.facts_text(prof)
    assert "a@b.com" not in f and "123" not in f and "Test Person" not in f
