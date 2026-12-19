from jobbot.sites.profile_refresh import decide, default_version, suggest_headline
import datetime as dt
import pytest


def test_first_swap_adopts_live_as_a():
    a, target, adopted = decide("Old headline", None, "New B", "b")
    assert (a, target, adopted) == ("Old headline", "New B", False)


def test_evening_restores_a():
    a, target, _ = decide("New B", "Old headline", "New B", "a")
    assert target == "Old headline"


def test_hand_edit_becomes_new_a():
    a, target, adopted = decide("I typed this", "Old headline", "New B", "b")
    assert adopted and a == "I typed this" and target == "New B"


def test_unknown_a_when_live_is_b():
    with pytest.raises(RuntimeError):
        decide("New B", None, "New B", "a")


def test_default_version_by_time():
    assert default_version(dt.datetime(2026, 12, 19, 9, 0)) == "b"
    assert default_version(dt.datetime(2026, 12, 19, 20, 0)) == "a"


def test_suggestion_uses_only_resume_facts(prof):
    s = suggest_headline(prof)
    assert "Software Engineer" in s and "3+ Years" in s and "Python" in s
