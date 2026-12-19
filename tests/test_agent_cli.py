import pytest

from jobbot.interfaces import agent_cli


def test_convert_types():
    assert agent_cli._convert("num", "16") == 16
    assert agent_cli._convert("num", "2.5") == 2.5
    assert agent_cli._convert("list", "Noida, Pune") == ["Noida", "Pune"]
    assert agent_cli._convert("bool", "yes") is True


def test_confirm_needs_flag():
    with pytest.raises(SystemExit) as e:
        agent_cli.confirm("answers", False)
    assert e.value.code == 1


def test_confirmations_are_not_settable():
    from jobbot.constants import AGENT_SETTABLE
    assert "answers.reviewed" not in AGENT_SETTABLE and "refresh.approved" not in AGENT_SETTABLE
