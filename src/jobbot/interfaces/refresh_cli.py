"""Command line for the twice-a-day profile refresh.

  jobbot-refresh run [a|b]                 set that headline version now (default: by time of day)
  jobbot-refresh schedule                  create the two Windows scheduled tasks (morning + evening)
  jobbot-refresh unschedule                remove them
  jobbot-refresh status                    show the tasks

For a second person (another resume, another sign-in) add, to any command:
  --data-dir <folder> --browser-dir <folder> --name <label>
Each person then has their own profile, headline backup and saved Naukri sign-in.
"""
import argparse
import os
import subprocess
import sys


def _apply_env(args):
    """Folders are read when jobbot.paths is imported, so set them first."""
    if args.data_dir:
        os.environ["JOBBOT_DATA_DIR"] = os.path.abspath(args.data_dir)
    if args.browser_dir:
        os.environ["JOBBOT_BROWSER_DIR"] = os.path.abspath(args.browser_dir)


def _task_names(name):
    from jobbot.config import cfg
    pre = cfg("settings.refresh.task_prefix") + (name or "")
    return pre + "Morning", pre + "Evening"


def _command(args, version):
    parts = [f'"{sys.executable}"', "-m", "jobbot.interfaces.refresh_cli", "run", version]
    if args.data_dir:
        parts += ["--data-dir", f'"{os.path.abspath(args.data_dir)}"']
    if args.browser_dir:
        parts += ["--browser-dir", f'"{os.path.abspath(args.browser_dir)}"']
    return " ".join(parts)


def _schtasks(*a):
    return subprocess.run(["schtasks", *a], capture_output=True, text=True)


def schedule(args):
    from jobbot.config import cfg
    from jobbot.paths import ROOT
    morning, evening = _task_names(args.name)
    for task, at, ver in ((morning, cfg("settings.refresh.morning_time"), cfg("settings.refresh.morning_version")),
                          (evening, cfg("settings.refresh.evening_time"), cfg("settings.refresh.evening_version"))):
        tr = f'cmd /c "cd /d "{ROOT}" && set PYTHONPATH={ROOT / "src"} && {_command(args, ver)}"'
        r = _schtasks("/Create", "/TN", task, "/TR", tr, "/SC", "DAILY", "/ST", at, "/F")
        print(task, "at", at, "->", "created" if r.returncode == 0 else r.stderr.strip())


def unschedule(args):
    for task in _task_names(args.name):
        r = _schtasks("/Delete", "/TN", task, "/F")
        print(task, "->", "removed" if r.returncode == 0 else r.stderr.strip())


def status(args):
    for task in _task_names(args.name):
        r = _schtasks("/Query", "/TN", task, "/FO", "LIST")
        print(r.stdout.strip() if r.returncode == 0 else f"{task}: not scheduled")


def run(args):
    from jobbot.core import common, profile_store
    from jobbot.sites import profile_refresh
    prof = common.load_profile()
    if not prof:
        print("No profile yet. Upload a resume first.")
        return 1
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = common.launch(pw)
        try:
            return profile_refresh.run(ctx, prof, args.version)
        finally:
            ctx.close()


def main():
    ap = argparse.ArgumentParser(prog="jobbot-refresh", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["run", "schedule", "unschedule", "status"])
    ap.add_argument("version", nargs="?", choices=["a", "b"])
    ap.add_argument("--data-dir")
    ap.add_argument("--browser-dir")
    ap.add_argument("--name", default="", help="label added to the task names, e.g. brother")
    args = ap.parse_args()
    _apply_env(args)
    sys.exit({"run": run, "schedule": lambda a: schedule(a) or 0,
              "unschedule": lambda a: unschedule(a) or 0, "status": lambda a: status(a) or 0}[args.action](args))


if __name__ == "__main__":
    main()
