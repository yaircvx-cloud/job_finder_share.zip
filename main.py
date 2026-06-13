"""
Job Finder Bot — Community Manager / HR Community Roles in Israel
-----------------------------------------------------------------
Usage:
    python main.py                          # scrape + HTML report only
    python main.py --sheets "Job Leads"     # also write to Google Sheets
    python main.py --serve                  # open via HTTP server (localhost:8765)
"""

import json
import re
import webbrowser
import os
import sys
import argparse
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from scrapers.alljobs import get_all_jobs as get_alljobs
from scrapers.drushim import get_all_jobs as get_drushim
from scrapers.gmail_scraper import get_linkedin_jobs_from_gmail
from report_generator import (
    generate_report,
    infer_region,
    infer_job_type,
    infer_company_type,
    infer_experience,
    infer_language,
)


# ── Job filters & sorting ─────────────────────────────────────────────────────

def _extract_salary_max(job: dict):
    """Return the highest salary number found in the job text, or None."""
    text = " ".join([
        job.get("title", ""),
        job.get("description", ""),
        " ".join(job.get("requirements", [])),
    ])
    # Range with currency: "10,000-15,000 ₪"
    m = re.search(
        r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*[-–]\s*(\d{1,3}(?:,\d{3})*|\d{4,6})\s*'
        r'(?:₪|ש"ח|שח|nis|ils)',
        text, re.IGNORECASE,
    )
    if m:
        return int(m.group(2).replace(",", ""))
    # Single value: "15,000 ₪"
    m = re.search(
        r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*(?:₪|ש"ח|שח|nis|ils)',
        text, re.IGNORECASE,
    )
    if m:
        return int(m.group(1).replace(",", ""))
    # K-range: "10K-15K"
    m = re.search(r'(\d+(?:\.\d+)?)[Kk]\s*[-–]\s*(\d+(?:\.\d+)?)[Kk]', text)
    if m:
        return int(float(m.group(2)) * 1000)
    # Single K with salary context: "15K לחודש"
    m = re.search(
        r'(\d+(?:\.\d+)?)[Kk]\s*(?:₪|שח|nis|ils|לחודש|monthly|per\s*month)',
        text, re.IGNORECASE,
    )
    if m:
        return int(float(m.group(1)) * 1000)
    return None


_MARKETING_BLACKLIST = [
    "מנהל שיווק", "מנהלת שיווק", "מנהל/ת שיווק",
    "marketing manager", "social media manager",
    "מנהל מדיה חברתית", "מנהלת מדיה חברתית", "מנהל/ת מדיה",
    "digital marketing", "performance marketing",
    "content marketing manager", "brand manager",
    "מנהל מותג", "מנהלת מותג",
    "שיווק ומכירות", "vp marketing", "head of marketing",
    "cmo", "chief marketing officer",
]
_MARKETING_KEEP = [
    "קהילה", "community", "עובד", "employee",
    "hr ", " hr", "משאבי אנוש", "אירועים", "events",
    "חווית", "experience",
]

def _is_pure_marketing(job: dict) -> bool:
    title = job.get("title", "").lower()
    if not any(kw.lower() in title for kw in _MARKETING_BLACKLIST):
        return False
    return not any(kw.lower() in title for kw in _MARKETING_KEEP)


_REL_HIGH = ["מנהלת קהילה", "מנהל קהילה", "community manager"]
_REL_MED  = ["חווית עובד", "employee experience", "חווית לקוח", "people & culture"]
_REL_LOW  = ["חוויה", "experience", "קהילה", "community", "engagement"]

def _relevance(job: dict) -> int:
    title = job.get("title", "").lower()
    score = 0
    for kw in _REL_HIGH:
        if kw.lower() in title: score += 10
    for kw in _REL_MED:
        if kw.lower() in title: score += 5
    for kw in _REL_LOW:
        if kw.lower() in title: score += 2
    return score


# ── Google Sheets ─────────────────────────────────────────────────────────────

def print_sheets_setup():
    print("""
[Sheets] לא נמצא קובץ credentials.json בתיקיית הפרויקט.

הוראות הגדרת Google Sheets API:

  1. עבור ל: https://console.cloud.google.com/
  2. צור פרויקט חדש → APIs & Services → Library
     → הפעל "Google Sheets API" + "Google Drive API"
  3. APIs & Services → Credentials → Create Credentials → Service Account
     → תן שם → Create and Continue → Done
  4. לחץ על ה-Service Account → Keys → Add Key → JSON
     → הורד את הקובץ → שמור אותו כ: credentials.json בתיקיית הפרויקט
  5. פתח credentials.json → מצא "client_email"
     → שתף את ה-Google Sheet עם אותה כתובת (Editor)
  6. הרץ שוב: python main.py --sheets "שם הגיליון"
""")


def send_to_sheets(jobs: list[dict], spreadsheet_name: str) -> None:
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        print("[Sheets] חסרות ספריות. הרץ: pip install gspread google-auth")
        return

    creds_file = os.path.join(os.path.dirname(__file__), "credentials.json")
    if not os.path.exists(creds_file):
        print_sheets_setup()
        return

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    print("\n[Sheets] מתחבר ל-Google Sheets...")
    try:
        creds = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
        gc    = gspread.authorize(creds)
    except Exception as e:
        print(f"[Sheets] שגיאת אימות: {e}")
        return

    # Open or create spreadsheet
    try:
        sh = gc.open(spreadsheet_name)
        print(f"[Sheets] פתיחת גיליון קיים: '{spreadsheet_name}'")
    except gspread.SpreadsheetNotFound:
        print(f"[Sheets] יוצר גיליון חדש: '{spreadsheet_name}'...")
        sh = gc.create(spreadsheet_name)
        sh.share("", perm_type="anyone", role="writer")

    ws = sh.sheet1
    ws.clear()

    # Write header row
    headers = ["כותרת", "חברה", "מיקום", "אזור", "סוג משרה", "סוג חברה",
               "ניסיון", "שפה", "תיאור", "דרישות", "קישור", "מקור"]
    ws.update([headers])

    # Batch-write all job rows at once
    rows = []
    for job in jobs:
        rows.append([
            job.get("title", ""),
            job.get("company", ""),
            job.get("location", ""),
            job.get("region", ""),
            job.get("job_type", ""),
            job.get("company_type", ""),
            job.get("experience", ""),
            job.get("language", ""),
            job.get("description", "")[:400],
            " | ".join(job.get("requirements", [])),
            job.get("link", ""),
            job.get("source", ""),
        ])

    print(f"[Sheets] כותב {len(rows)} שורות...")
    ws.append_rows(rows, value_input_option="USER_ENTERED")

    print(f"[Sheets] הושלם — {len(rows)} שורות נכתבו ל-'{spreadsheet_name}'")
    print(f"         קישור: {sh.url}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Job Finder Bot — Community Manager Roles")
    parser.add_argument(
        "--sheets", metavar="NAME",
        help="שם ה-Google Spreadsheet אליו לייצא (דורש credentials.json)",
    )
    parser.add_argument(
        "--serve", action="store_true",
        help="פתח את הדוח דרך שרת HTTP (localhost:8765) במקום file://",
    )
    args = parser.parse_args()

    print("Job Finder Bot — Community Manager Roles in Israel")
    print("=" * 52)

    print("\n[1/4] Scraping AllJobs...")
    alljobs = get_alljobs()
    print(f"      נמצאו {len(alljobs)} משרות ב-AllJobs.")

    print("[2/4] Scraping Drushim...")
    drushim = get_drushim()
    print(f"      נמצאו {len(drushim)} משרות ב-Drushim.")

    print("[3/4] Fetching LinkedIn jobs from Gmail...")
    gmail_jobs = get_linkedin_jobs_from_gmail()
    print(f"      נמצאו {len(gmail_jobs)} משרות מ-LinkedIn (Gmail).")

    all_jobs = alljobs + drushim + gmail_jobs

    # Enrich with all inferred fields before report & sheets export
    for job in all_jobs:
        job["region"]       = infer_region(job.get("location", ""))
        job["job_type"]     = infer_job_type(job)
        job["company_type"] = infer_company_type(job)
        job["experience"]   = infer_experience(job)
        job["language"]     = infer_language(job)

    # ── Apply filters ──────────────────────────────────────────────────────
    before = len(all_jobs)
    all_jobs = [j for j in all_jobs if not _is_pure_marketing(j)]
    removed_mkt = before - len(all_jobs)
    if removed_mkt:
        print(f"      סוננו {removed_mkt} משרות שיווק טהורות.")

    before = len(all_jobs)
    all_jobs = [j for j in all_jobs if (_extract_salary_max(j) or 99999) >= 15000]
    removed_sal = before - len(all_jobs)
    if removed_sal:
        print(f"      סוננו {removed_sal} משרות עם שכר מפורש מתחת ל-15,000 ₪.")

    # ── Sort by relevance ───────────────────────────────────────────────────
    all_jobs.sort(key=_relevance, reverse=True)
    print(f"      משרות ממוינות לפי רלוונטיות.")

    print(f"\n[4/4] יוצר דוח HTML עם {len(all_jobs)} משרות...")
    output_file = os.path.join(os.path.dirname(__file__), "job_report.html")
    generate_report(all_jobs, output_path=output_file)
    print(f"      הדוח נשמר: {output_file}")

    # Write last_scan.json so the report page can detect a new scan
    scan_ts_file = os.path.join(os.path.dirname(__file__), "last_scan.json")
    with open(scan_ts_file, "w", encoding="utf-8") as f:
        json.dump({"ts": datetime.now().isoformat(), "count": len(all_jobs)}, f)

    if args.sheets:
        send_to_sheets(all_jobs, args.sheets)

    print("\nפותח את הדוח...")
    if args.serve:
        webbrowser.open("http://localhost:8765/job_report.html")
        print("    http://localhost:8765/job_report.html")
        print("    (וודא ש-serve.py רץ ברקע)")
    else:
        webbrowser.open(f"file:///{output_file.replace(os.sep, '/')}")

    print("סיום!")


if __name__ == "__main__":
    main()
