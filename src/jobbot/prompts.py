"""Every sentence the person reads or is asked, in one place.

(The text sent to recruiters - connection notes and messages - is in config/templates.yaml,
because a person may want to reword it. The words below are only for jobbot's own screens.)
"""

INTRO = "\njobbot ready."
PROMPT = "jobbot> "

MENU = """
 ┌──────────────── jobbot menu ────────────────┐
  1  Read my resume (scan)
  2  Setup: answer a few questions (CTC, notice, relocation...)
  3  Sign in (Naukri / LinkedIn)
  4  Apply on Naukri
  5  Apply on LinkedIn (Easy Apply)
  6  Apply on both
  7  Send connection requests to hiring people (LinkedIn)
  8  Message new connections (HR/managers) with my resume
  9  Dry run (nothing is applied or sent)
  (type `todo` for company-site-only jobs to apply yourself,
   `profile` to see what is missing, `report` for the latest log,
   `mode` to see or switch rules / AI answering)
  0  Exit
 └──────────────────────────────────────────────┘"""

NO_RESUME = "\nNo resume found. Put your resume PDF in:\n  {folder}\nthen choose 1 below."
RESUME_REREAD = "\nResume read again (your own edits were kept)."
PROFILE_LOADED = "\nProfile loaded: {name}, {years} yrs, {skills} skills."
UNKNOWN_COMMAND = "Unknown command. Type 'menu' or 'help'."
NO_PROFILE = "No profile yet. Choose 1 first."
NO_PDF = "No PDF in {folder}. Copy your resume there first."
WHICH_RESUME = "Which resume?"

SETUP_HELP = "Press Enter to keep the value shown in [brackets]."
SETUP_SKILLS_1 = "\nYears per skill (used for 'how many years of X' questions)."
SETUP_SKILLS_2 = "Values come from your resume's role dates (a lower bound). Fix any that is not true."
SETUP_SKILLS_3 = "Leave blank to skip questions about that skill."
SETUP_REVIEWED = "Are all these answers true and ready? (yes/no)"
SETUP_SAVED = "Saved. For special rules (like face-to-face interview = No) edit the 'Your own answer rules' table in the web UI."

ASK_TITLES = "Job titles to search"
ASK_CITY = "Your current city"
ASK_LOCATIONS = "Job locations (use Remote for remote)"
ASK_EXPERIENCE = "Years of experience for search filters"
ASK_CURRENT_CTC = "Current CTC in LPA"
ASK_EXPECTED_CTC = "Expected CTC in LPA"
ASK_NOTICE = "Notice period in days"
ASK_RELOCATE = "Cities you really accept to relocate to"
ASK_MY_TITLE = "Your job title for connection notes (e.g. Software Engineer)"
ASK_NOTE_LIMIT = "Note length limit (200 free, 300 Premium)"
ASK_BLOCKED_WORDS = "Skip jobs whose title has"
ASK_BLOCKED_COMPANIES = "Never apply to these companies"

LOCKED = ("Real applying is locked until you confirm your answers are true.\n"
          "Run `setup` (2) and answer yes at the end, or use a dry run.")
SIGN_IN_HELP = "A Chrome window opens. Sign in yourself, then close the window. jobbot never sees your password."

UI_ALREADY_RUNNING = "Something is already running. Stop it first."
UI_TICK_REVIEWED = "Tick 'My answers are true' in the Profile tab first."
UI_NO_PROFILE = "No profile yet. Upload a resume first."
UI_PDF_ONLY = "PDF only."
UI_BAD_PDF = "Not a valid PDF (or too large)."
UI_BAD_COMMAND = "Bad command"
UI_NOTHING_TO_RESET = "Nothing to reset for that field."

MISSING_LABELS = {
    "locations": "Job locations", "current_city": "Current city",
    "current_ctc_lpa": "Current CTC", "expected_ctc_lpa": "Expected CTC",
    "notice_period_days": "Notice period", "relocate_cities": "Relocation cities",
}
MISSING_REVIEW = "Confirm your answers are true"

REFRESH_NEED_B = ("No approved headline yet. Open the Profile tab, check the suggested headline, "
                  "edit it so every word is true, tick 'approved' and save.")
REFRESH_WRONG_ACCOUNT = "a different account is signed in; nothing changed"
REFRESH_A_UNKNOWN = "version A is unknown; the live headline equals version B. Put the original headline in {file}"
REFRESH_ADOPTED = "headline was edited by hand; adopted the live one as version A"
REFRESH_SET = "headline set to version {v}"
REFRESH_NOT_SEEN = "saved, but the new headline was not seen on the page"
REFRESH_FAILED = "FAILED: {why}"
# ---- optional AI mode: the instructions given to the person's own AI service ----
AI_SYSTEM = (
    "You fill in a job application question for a candidate. You are given FACTS about the candidate "
    "and ONE question. Rules: (1) Use only the FACTS. Never assume or invent anything. "
    "(2) If the FACTS do not clearly give the answer, reply exactly SKIP. "
    "(3) Reply with ONLY the answer: Yes, No, or a plain number. No explanation. "
    "(4) If options are listed, reply with exactly one option copied word for word, or SKIP. "
    "(5) Never answer about ID numbers, date of birth, passwords or bank details: reply SKIP."
)
AI_USER = "FACTS:\n{facts}\n\nQUESTION: {question}\n{options}\nAnswer:"
AI_OPTIONS = "OPTIONS (pick one exactly): {options}"
MODE_LINE_RULES = "Answer mode: rules only (no AI service used)."
MODE_LINE_AI = "Answer mode: AI helper ON ({provider}). Used only for questions the rules cannot answer."
MODE_LINE_AI_OFF_NO_KEY = "AI helper is ticked but no key is set in .env, so rules only."
AI_USED_LINE = "  [ai] {question} -> {answer}"
# What an agent should ask the person for each missing field (jobbot-agent status).
MISSING_QUESTIONS = {
    "preferences.current_ctc_lpa": "What is your current CTC in LPA?",
    "preferences.expected_ctc_lpa": "What is your expected CTC in LPA?",
    "preferences.notice_period_days": "What is your notice period in days?",
    "preferences.current_city": "Which city do you live in now?",
    "preferences.locations": "Which cities should jobs be in (Remote is allowed)?",
    "preferences.relocate_cities": "Which cities would you really relocate to?",
}
AGENT_NO_RESUME = "No resume found. Ask the person to copy their resume PDF into: {folder}"
AGENT_NEED_FLAG = "Refused: --user-confirmed is required. Only use it after the person plainly said yes in chat."
# ---- mode switch ----
MODE_NO_PROFILE = "No profile yet. Scan your resume first."
MODE_SET_RULES = "Switched to RULES mode. No AI service is used."
MODE_SET_AI = "Switched to AI mode ({provider}). Used only for questions the rules cannot answer."
MODE_SET_AI_NOKEY = "Switch saved as ON, but no key is set in .env, so jobbot still runs in rules mode until you add one."
MODE_TEST_OK = "AI connection works ({provider})."
MODE_TEST_FAIL = "AI connection failed. Check JOBBOT_AI_PROVIDER, JOBBOT_AI_MODEL, JOBBOT_AI_API_KEY (and JOBBOT_AI_BASE_URL) in .env."
MODE_TEST_NO_KEY = "No key set in .env. Nothing to test."
MODE_USAGE = "Use: mode   |   mode rules   |   mode ai   |   mode test"
AI_TEST_USER = "Reply with exactly one word: Yes"
AI_USES = ["answers a screening question the rules could not answer (Yes/No, a number, or one listed option)"]
AI_NEVER = ["choose or rank jobs", "write messages or connection notes", "change your profile",
            "answer PAN, Aadhaar, date of birth, passwords or bank details", "send your name, email or phone"]
