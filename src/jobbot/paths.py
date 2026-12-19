"""Every folder and file location in one place, so no other file builds a path by hand.

Values can be changed in the `.env` file at the project root (see `.env.example`).
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # the project folder (has pyproject.toml)


def _load_env(path):
    """Tiny .env reader (KEY=value per line). Real environment variables win over the file."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env(ROOT / ".env")


def _dir(env_name, default):
    p = Path(os.environ.get(env_name) or default)
    return p if p.is_absolute() else ROOT / p


CONFIG_DIR = _dir("JOBBOT_CONFIG_DIR", "config")            # tunable settings (yaml)
DATA_DIR = _dir("JOBBOT_DATA_DIR", "data")                  # everything private to the person
RESUME_DIR = DATA_DIR / "resume"                            # drop the resume PDF here
PROFILE = DATA_DIR / "profile.yaml"                         # built from the resume + your edits
RUNS = DATA_DIR / "runs"                                    # logs, counters, company-site todo list
STATE = RUNS / "state.json"
BROWSER_DIR = _dir("JOBBOT_BROWSER_DIR", ".browser_profile")  # saved sign-in sessions (private)
WEB_DIR = Path(__file__).resolve().parent / "interfaces" / "web"

CHROME_CHANNEL_ENV = os.environ.get("JOBBOT_CHROME_CHANNEL", "")   # optional override, e.g. "msedge"
UI_PORT_ENV = os.environ.get("JOBBOT_UI_PORT", "")                 # optional override of the UI port
