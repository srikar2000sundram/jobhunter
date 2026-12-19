from jobbot.core import ai


def _env(monkeypatch, on):
    values = {"JOBBOT_AI_PROVIDER": "anthropic", "JOBBOT_AI_MODEL": "m", "JOBBOT_AI_API_KEY": "k"}
    for k, v in values.items():
        if on:
            monkeypatch.setenv(k, v)
        else:
            monkeypatch.delenv(k, raising=False)


def test_four_combinations(prof, monkeypatch):
    for key in (False, True):
        for switch in (False, True):
            _env(monkeypatch, key)
            prof["ai"] = {"enabled": switch}
            s = ai.status(prof)
            assert s["mode"] == ("ai" if key and switch else "rules")
            assert s["switch_on"] == switch and s["key_configured"] == key


def test_set_switch_messages(prof, monkeypatch):
    _env(monkeypatch, False)
    assert "no key" in ai.set_switch(prof, True).lower() and prof["ai"]["enabled"] is True
    assert "RULES" in ai.set_switch(prof, False) and prof["ai"]["enabled"] is False


def test_test_connection(prof, monkeypatch):
    _env(monkeypatch, False)
    assert ai.test_connection()[0] is False
    _env(monkeypatch, True)
    monkeypatch.setattr(ai, "_call", lambda s, u: "Yes")
    assert ai.test_connection()[0] is True
    monkeypatch.setattr(ai, "_call", lambda s, u: None)
    assert ai.test_connection()[0] is False


def test_test_message_has_no_profile_facts(monkeypatch):
    _env(monkeypatch, True)
    seen = {}
    monkeypatch.setattr(ai, "_call", lambda s, u: seen.setdefault("u", u) and "Yes")
    ai.test_connection()
    assert seen["u"] == "Reply with exactly one word: Yes"
