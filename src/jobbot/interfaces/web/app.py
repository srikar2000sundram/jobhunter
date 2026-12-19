"""Local web UI for jobbot.   Run:  python ui.py   (address is in config/settings.yaml > ui)

Only listens on this computer. Shows what was read from the resume, lets you change anything
(your changes are remembered and never overwritten by a re-scan), starts sign-in and runs,
and shows logs and the company-site todo list with links.
"""
import csv
import os
import re
import subprocess
import sys
import threading
import webbrowser

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

from jobbot.core import common
from jobbot.core import profile_store
from jobbot.services import tracker
from jobbot.core.common import RESUME_DIR, RUNS, load_profile
from jobbot.core import ai
from jobbot.sites import profile_refresh
from jobbot.paths import BROWSER_DIR, ROOT, WEB_DIR
from jobbot import prompts as P
from jobbot.config import cfg
from jobbot.constants import (LOGIN_COMMANDS, REFRESH_COMMANDS, RUN_COMMAND_RE as RUN_OK, RUN_LOG_FILENAME_RE,
                              SAFE_FILENAME_RE as SAFE_NAME, TODO_STATUSES)
from jobbot.paths import UI_PORT_ENV

app = FastAPI()
UI_HOST, UI_PORT = cfg("settings.ui.host"), int(UI_PORT_ENV or cfg("settings.ui.port"))
JOB = {"proc": None, "lines": [], "name": ""}


def _pump(proc):
    for line in proc.stdout:
        JOB["lines"].append(line.rstrip())
        JOB["lines"] = JOB["lines"][-400:]
    JOB["lines"].append(f"[finished, exit code {proc.wait()}]")


def _child_env():
    """Lets the run process import the jobbot package even when it is not installed."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    return env


def _start(args, name):
    p = JOB["proc"]
    if p and p.poll() is None:
        raise HTTPException(409, P.UI_ALREADY_RUNNING)
    JOB.update(lines=[f"$ {name}"], name=name)
    JOB["proc"] = subprocess.Popen([sys.executable, "-u", "-m", "jobbot.interfaces.runner", *args],
                                   cwd=str(ROOT), env=_child_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace")
    threading.Thread(target=_pump, args=(JOB["proc"],), daemon=True).start()


def _missing(prof):
    p, a, out = prof["preferences"], prof["answers"], []
    for key, label in P.MISSING_LABELS.items():
        if p.get(key) in (None, "", []):
            out.append(label)
    if not a.get("reviewed"):
        out.append(P.MISSING_REVIEW)
    return out


@app.get("/api/state")
def state():
    try:
        prof, _ = profile_store.ensure_fresh()           # new/changed resume => read it again
    except Exception as e:
        prof = load_profile()
        JOB["lines"].append(f"[resume scan problem: {str(e)[:100]}]")
    p = JOB["proc"]
    pdfs = sorted(x.name for x in RESUME_DIR.glob("*.pdf")) if RESUME_DIR.exists() else []
    return {"profile": prof, "pdfs": pdfs, "missing": _missing(prof) if prof else [],
            "running": bool(p and p.poll() is None), "job": JOB["name"], "log": JOB["lines"][-200:],
            "signed_in": BROWSER_DIR.exists(),
            "ai_configured": ai.configured(), "mode_line": ai.mode_line(prof) if prof else "",
            "ai": ai.status(prof) if prof else None,
            "suggested_headline": profile_refresh.suggest_headline(prof) if prof else "",
            "defaults": cfg("settings.daily_limits_default"),
            "note_default": cfg("settings.notes.default_note_limit")}


@app.post("/api/profile")
async def set_profile(req: Request):
    new = await req.json()
    old = load_profile()
    if not old:
        raise HTTPException(400, P.UI_NO_PROFILE)
    for sec in ("preferences", "answers", "limits", "connect", "refresh", "ai"):
        if sec in new:
            old.setdefault(sec, {}).update(new[sec])
    profile_store.save(old)                              # records what you changed vs the resume
    return {"ok": True}


@app.post("/api/reset")
async def reset(req: Request):
    key = (await req.json()).get("key", "")
    prof = load_profile()
    if not prof or key not in prof.get("meta", {}).get("baseline", {}):
        raise HTTPException(400, P.UI_NOTHING_TO_RESET)
    common.save_profile(profile_store.reset_field(prof, key))
    return {"ok": True}


@app.post("/api/upload")
async def upload(req: Request):
    name = SAFE_NAME.sub("_", req.headers.get("x-filename", "resume.pdf"))
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, P.UI_PDF_ONLY)
    data = await req.body()
    if not data.startswith(b"%PDF") or len(data) > cfg("settings.ui.max_upload_bytes"):
        raise HTTPException(400, P.UI_BAD_PDF)
    RESUME_DIR.mkdir(parents=True, exist_ok=True)
    path = RESUME_DIR / name
    path.write_bytes(data)
    common.save_profile(profile_store.scan(path, load_profile()))   # read it at once
    return {"ok": True, "name": name}


@app.post("/api/scan")
async def scan(req: Request):
    pdf = (await req.json()).get("pdf")
    path = RESUME_DIR / SAFE_NAME.sub("_", pdf or "")
    if not path.is_file():
        raise HTTPException(400, "Resume not found.")
    common.save_profile(profile_store.scan(path, load_profile()))
    return {"ok": True}


@app.post("/api/run")
async def run(req: Request):
    cmd = (await req.json()).get("cmd", "").strip()
    if cmd in LOGIN_COMMANDS or cmd in REFRESH_COMMANDS:
        _start(cmd.split(), cmd)
    elif RUN_OK.match(cmd):
        prof = load_profile()
        if not prof:
            raise HTTPException(400, P.UI_NO_PROFILE)
        if " dry" not in cmd and not prof["answers"].get("reviewed"):
            raise HTTPException(400, P.UI_TICK_REVIEWED)
        _start(cmd.split(), cmd)
    else:
        raise HTTPException(400, P.UI_BAD_COMMAND)
    return {"ok": True}


@app.post("/api/ai/test")
def ai_test():
    ok, msg = ai.test_connection()
    return {"ok": ok, "message": msg}


@app.post("/api/stop")
def stop():
    p = JOB["proc"]
    if p and p.poll() is None:
        p.terminate()
    return {"ok": True}


@app.get("/api/todo")
def todo():
    return tracker._read()


@app.post("/api/todo/{site}/{job_id}/{status}")
def todo_mark(site: str, job_id: str, status: str):
    if status not in TODO_STATUSES:
        raise HTTPException(400, "bad status")
    rows = tracker._read()
    for r in rows:
        if r["site"] == site and r["job_id"] == job_id:
            r["status"] = status
    tracker._write(rows)
    return {"ok": True}


@app.get("/api/runs")
def runs():
    return sorted((f.name for f in RUNS.glob("2*.csv")), reverse=True) if RUNS.exists() else []


@app.get("/api/runs/{name}")
def run_rows(name: str):
    f = RUNS / name
    if not RUN_LOG_FILENAME_RE.fullmatch(name) or not f.is_file():
        raise HTTPException(404)
    with open(f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@app.get("/", response_class=HTMLResponse)
def index():
    return (WEB_DIR / "index.html").read_text(encoding="utf-8")


def main():
    RUNS.mkdir(parents=True, exist_ok=True)
    threading.Timer(1.2, lambda: webbrowser.open(f"http://{UI_HOST}:{UI_PORT}")).start()
    uvicorn.run(app, host=UI_HOST, port=UI_PORT, log_level="warning")


if __name__ == "__main__":
    main()
