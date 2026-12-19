"""Non-interactive entry used by the web UI.

  python runner.py login naukri|linkedin      opens a browser; close the window when signed in
  python runner.py apply naukri dry limit=3   same as the terminal command
"""
import sys

from jobbot.core import common
from jobbot.interfaces.terminal import SITES, JobBot


def login(site):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = common.launch(pw)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(SITES[site])
        print(f"Sign in to {site} in the browser window, then CLOSE the window.", flush=True)
        ctx.wait_for_event("close", timeout=0)
    print("Session saved.", flush=True)


def main():
    args = sys.argv[1:]
    if args[:1] == ["login"] and len(args) == 2 and args[1] in SITES:
        login(args[1])
    elif args[:1] == ["refresh"] and len(args) == 2:
        from jobbot.interfaces import refresh_cli
        sys.argv = ["jobbot-refresh", "run", args[1]]
        refresh_cli.main()
    elif args[:1] == ["apply"]:
        JobBot().do_apply(" ".join(args[1:]))
    else:
        print("usage: runner.py login <site> | apply <naukri|linkedin|both|connect|message> [dry] [limit=N]")


if __name__ == "__main__":
    main()
