"""Fixed values that never change per person. (Values a person may want to tune live in config/*.yaml.)"""
import re

APP_NAME = "jobbot"

# Sites jobbot knows how to drive. Their URLs and selectors are in config/sites.yaml.
SITE_NAUKRI = "naukri"
SITE_LINKEDIN = "linkedin"
SITES = (SITE_NAUKRI, SITE_LINKEDIN)

# What `apply <what>` accepts.
APPLY_TARGETS = ("naukri", "linkedin", "both", "connect", "message")
FLAG_DRY = "dry"                     # nothing is applied or sent
FLAG_LIMIT_PREFIX = "limit="         # e.g. limit=3

# The web UI may start only commands that match this (keeps the server from running anything else).
RUN_COMMAND_RE = re.compile(
    r"^apply (naukri|linkedin|both|connect|message)( dry)?( limit=\d{1,3})?$")
LOGIN_COMMANDS = ("login naukri", "login linkedin")
REFRESH_COMMANDS = ("refresh a", "refresh b")

# Status of a company-site job in the todo list.
TODO, DONE, SKIP = "todo", "done", "skip"
TODO_STATUSES = (TODO, DONE, SKIP)

# Result words written to the run log (one per job or person).
R_APPLIED, R_SKIPPED, R_FAILED, R_DRY = "applied", "skip", "failed", "dry"
R_SENT, R_LIMIT, R_QUOTA = "sent", "LIMIT", "QUOTA"

# Column names of the CSV files.
RUN_LOG_COLUMNS = ["time", "site", "job_id", "title", "result", "note", "link"]
TODO_COLUMNS = ["date", "site", "job_id", "title", "company", "url", "status", "note"]

# Resume fields the profile derives from the PDF (these show "from resume" in the UI).
RESUME_SCALAR_FIELDS = [
    "preferences.target_titles", "preferences.current_city", "preferences.locations",
    "preferences.experience_years", "answers.total_years", "connect.my_title",
]
SKILL_FIELD_PREFIX = "answers.skill_years."

# Safe file names for uploads.
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]")
RUN_LOG_FILENAME_RE = re.compile(r"[0-9_]+_[a-z_]+\.csv")

# Profile refresh
HEADLINE_BACKUP_FILE = "headline_a.txt"       # inside the data folder: the original headline (version A)
REFRESH_LOG_FILE = "refresh.log"
REFRESH_VERSIONS = ("a", "b")
# Optional AI mode
AI_PROVIDERS = ("anthropic", "openai")
AI_SKIP = "SKIP"
MODE_RULES, MODE_AI = "rules", "ai"
# Agent command line (jobbot-agent): which profile fields an agent may set, and their type.
# Confirmations (answers.reviewed, refresh.approved) are NOT here: they have their own command.
AGENT_SETTABLE = {
    "preferences.current_ctc_lpa": "num", "preferences.expected_ctc_lpa": "num",
    "preferences.notice_period_days": "num", "preferences.experience_years": "num",
    "preferences.current_city": "str", "preferences.locations": "list",
    "preferences.relocate_cities": "list", "preferences.target_titles": "list",
    "preferences.blocked_title_words": "list", "preferences.blocked_companies": "list",
    "connect.my_title": "str", "connect.note_limit": "num", "answers.total_years": "num",
    "refresh.headline_b": "str", "ai.enabled": "bool",
}
AGENT_CONFIRMS = {"answers": "answers.reviewed", "headline": "refresh.approved"}