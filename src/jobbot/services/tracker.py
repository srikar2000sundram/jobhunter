"""Track jobs that can only be applied on the company site, so you can apply yourself.

File: runs/company_site_jobs.csv  (open it in Excel too).  Status: todo / done / skip.
"""
import csv
import datetime as dt
import webbrowser

from jobbot.core.common import RUNS

FILE = RUNS / "company_site_jobs.csv"
COLS = ["date", "site", "job_id", "title", "company", "url", "status", "note"]


def _read():
    if not FILE.exists():
        return []
    with open(FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(rows):
    RUNS.mkdir(parents=True, exist_ok=True)
    with open(FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)


def add(site, job_id, title, company, url, note=""):
    rows = _read()
    if any(r["site"] == site and r["job_id"] == job_id for r in rows):
        return False
    rows.append({"date": dt.date.today().isoformat(), "site": site, "job_id": job_id,
                 "title": title[:90], "company": company[:60], "url": url,
                 "status": "todo", "note": note})
    _write(rows)
    return True


def show(status="todo"):
    rows = [r for r in _read() if r["status"] == status]
    if not rows:
        print(f"No '{status}' company-site jobs yet.")
        return
    for i, r in enumerate(rows, 1):
        print(f"{i:>3}. [{r['site']}] {r['title']} | {r['company']} | {r['date']}"
              + (f" | {r['note']}" if r["note"] else ""))
    print(f"\nFile: {FILE}\nUse: todo open N   (opens in your browser)   todo done N   todo skip N")


def _nth(n):
    rows = _read()
    todo = [r for r in rows if r["status"] == "todo"]
    if not 1 <= n <= len(todo):
        print("No such number. Run `todo` to see the list.")
        return None, rows
    return todo[n - 1], rows


def open_job(n):
    r, _ = _nth(n)
    if r:
        webbrowser.open(r["url"])
        print("Opened:", r["title"], "-", r["company"], "(after you apply, run: todo done %d)" % n)


def mark(n, status):
    r, rows = _nth(n)
    if r:
        for x in rows:
            if x["site"] == r["site"] and x["job_id"] == r["job_id"]:
                x["status"] = status
        _write(rows)
        print(f"Marked '{r['title']}' as {status}.")
