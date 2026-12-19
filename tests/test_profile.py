from jobbot.core import profile_store as ps
from jobbot.core.resume_parser import parse_roles


def test_roles_skip_education_and_split_company_city():
    lines = ["Software Engineer  Jul 2021 - Present", "Acme Corp Noida, UP",
             "Built APIs with Python.",
             "B.Tech Computer Science  Aug 2017 - Jun 2021", "Some University"]
    roles = parse_roles(lines)
    assert len(roles) == 1                         # education is not a job
    assert roles[0]["title"] == "Software Engineer"
    assert roles[0]["company"] == "Acme Corp"
    assert roles[0]["location"] == "Noida"


def test_edit_is_remembered_and_reset(prof):
    prof["preferences"]["current_city"] = "Noida"
    prof["meta"]["baseline"] = ps.baseline_of(prof)
    prof["preferences"]["current_city"] = "Pune"            # the person changes it
    ps.mark_edits(prof)
    assert "preferences.current_city" in prof["meta"]["edited"]
    ps.reset_field(prof, "preferences.current_city")         # back to the resume value
    assert prof["preferences"]["current_city"] == "Noida"
    assert "preferences.current_city" not in prof["meta"]["edited"]
