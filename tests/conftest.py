"""Shared test data: a made-up person, so no real resume is needed."""
import pytest


@pytest.fixture
def prof():
    return {
        "candidate": {"name": "Test Person", "skills_found_in_resume": ["Python", "LangGraph", "LangChain"],
                      "years_experience_in_resume": 3, "location_in_resume": "Noida",
                      "roles_in_resume": [], "degrees_in_resume": []},
        "preferences": {"target_titles": ["AI Engineer"], "current_city": "Noida",
                        "locations": ["Noida", "Gurugram"], "experience_years": 3,
                        "current_ctc_lpa": 15, "expected_ctc_lpa": 24, "notice_period_days": 15,
                        "relocate_cities": ["Pune", "Bengaluru"], "blocked_title_words": [],
                        "blocked_companies": []},
        "answers": {"reviewed": True, "total_years": 3, "skill_years": {"python": 3},
                    "rules": [{"match": "face.to.face", "answer": "No"}]},
        "connect": {"my_title": "Software Engineer", "note_limit": 200},
        "meta": {"resume_hash": "x", "baseline": {}, "edited": []},
    }
