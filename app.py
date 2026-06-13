"""
Job Finder — Railway Entry Point
---------------------------------
- Writes Gmail credentials from environment variables on startup.
- Serves job_report.html on the Railway-provided PORT.
- Runs the scanner immediately in the background, then every 8 hours.
- Shows a loading placeholder until the first scan completes.

Required environment variables on Railway:
    GMAIL_CREDENTIALS_B64   base64-encoded gmail_credentials.json
    GMAIL_TOKEN_B64         base64-encoded gmail_token.json
"""

import base64
import http.server
import json
import os
import re
import sys
import threading
import time
import traceback
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

PORT               = int(os.environ.get("PORT", 8765))
SCAN_INTERVAL      = 8 * 60 * 60   # 8 hours in seconds
DRUSHIM_CACHE_FILE = os.path.join(ROOT, "drushim_cache.json")
SYNC_TOKEN         = os.environ.get("SYNC_TOKEN", "")


# ── Write credential files from env vars ─────────────────────────────────────

def _write_from_b64_env(env_var: str, filename: str) -> bool:
    # Show all env var names to confirm Railway is injecting them
    gmail_keys = [k for k in os.environ if "GMAIL" in k.upper()]
    print(f"[startup] env vars containing 'GMAIL': {gmail_keys}")

    val = os.environ.get(env_var, "")
    print(f"[startup] {env_var}: raw len={len(val)}")
    val = val.strip()
    if not val:
        print(f"[startup] {env_var} is empty or not set — skipping {filename}")
        return False
    print(f"[startup] {env_var}: stripped len={len(val)}, "
          f"first10={val[:10]!r}, last10={val[-10:]!r}")
    try:
        decoded = base64.b64decode(val)
        path = os.path.join(ROOT, filename)
        with open(path, "wb") as f:
            f.write(decoded)
        size = os.path.getsize(path)
        print(f"[startup] wrote {path} — {size} bytes")
        return True
    except Exception as e:
        print(f"[startup] ERROR writing {filename}: {e}")
        return False


_write_from_b64_env("GMAIL_CREDENTIALS_B64", "gmail_credentials.json")
_write_from_b64_env("GMAIL_TOKEN_B64",       "gmail_token.json")


# ── Filter & sort functions (inline — no dependency on main.py) ───────────────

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


def _extract_salary_max(job: dict):
    text = " ".join([job.get("title",""), job.get("description",""),
                     " ".join(job.get("requirements", []))])
    m = re.search(
        r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*[-–]\s*(\d{1,3}(?:,\d{3})*|\d{4,6})\s*(?:₪|ש"ח|שח|nis|ils)',
        text, re.IGNORECASE)
    if m: return int(m.group(2).replace(",", ""))
    m = re.search(r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*(?:₪|ש"ח|שח|nis|ils)', text, re.IGNORECASE)
    if m: return int(m.group(1).replace(",", ""))
    m = re.search(r'(\d+(?:\.\d+)?)[Kk]\s*[-–]\s*(\d+(?:\.\d+)?)[Kk]', text)
    if m: return int(float(m.group(2)) * 1000)
    m = re.search(r'(\d+(?:\.\d+)?)[Kk]\s*(?:₪|שח|nis|ils|לחודש|monthly|per\s*month)', text, re.IGNORECASE)
    if m: return int(float(m.group(1)) * 1000)
    return None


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


# ── Placeholder HTML ──────────────────────────────────────────────────────────

def _write_placeholder():
    path = os.path.join(ROOT, "job_report.html")
    if os.path.exists(path):
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta http-equiv="refresh" content="15"/>
  <title>טוען משרות...</title>
  <style>
    body { font-family: Arial, sans-serif; text-align: center;
           padding: 80px 20px; background: #f4f6fb; color: #1a1a2e; }
    h1 { font-size: 1.8rem; margin-bottom: 16px; }
    p  { color: #666; font-size: 1rem; }
    .spinner { font-size: 3rem; animation: spin 2s linear infinite; display:inline-block; }
    @keyframes spin { 100% { transform: rotate(360deg); } }
  </style>
</head>
<body>
  <div class="spinner">⏳</div>
  <h1>👑 נועם המלכה שלי מחפשת עבודה</h1>
  <p>מבצע סריקה ראשונה של משרות... הדף יתרענן אוטומטית.</p>
</body>
</html>""")


# ── Scanner ───────────────────────────────────────────────────────────────────

def _run_scan():
    """Run one full scrape-filter-report cycle. Each source is isolated."""
    start = datetime.now()
    print(f"\n[scanner] ══ סריקה מתחילה — {start.strftime('%d/%m/%Y %H:%M')} ══")
    all_jobs = []

    # ── AllJobs ──────────────────────────────────────────────────────────────
    try:
        from scrapers.alljobs import get_all_jobs as _get_alljobs
        jobs = _get_alljobs()
        all_jobs.extend(jobs)
        print(f"[scanner] AllJobs:  {len(jobs):>3} משרות ✓")
    except Exception:
        print("[scanner] AllJobs נכשל:")
        traceback.print_exc()

    # ── Drushim (מקאש מקומי או גירוד ישיר) ──────────────────────────────────
    try:
        if os.path.exists(DRUSHIM_CACHE_FILE):
            with open(DRUSHIM_CACHE_FILE, encoding="utf-8") as _f:
                _cached = json.load(_f)
            jobs = _cached.get("jobs", [])
            _ts  = _cached.get("ts", "?")
            print(f"[scanner] Drushim:  {len(jobs):>3} משרות (מקאש {_ts}) ✓")
        else:
            from scrapers.drushim import get_all_jobs as _get_drushim
            jobs = _get_drushim()
            print(f"[scanner] Drushim:  {len(jobs):>3} משרות (live) ✓")
        all_jobs.extend(jobs)
    except Exception:
        print("[scanner] Drushim נכשל:")
        traceback.print_exc()

    # ── Gmail / LinkedIn ──────────────────────────────────────────────────────
    try:
        from scrapers.gmail_scraper import get_linkedin_jobs_from_gmail
        jobs = get_linkedin_jobs_from_gmail()
        all_jobs.extend(jobs)
        print(f"[scanner] LinkedIn: {len(jobs):>3} משרות ✓")
    except Exception:
        print("[scanner] Gmail נכשל:")
        traceback.print_exc()

    print(f"[scanner] סה\"כ לפני סינון: {len(all_jobs)} משרות")

    # ── Enrich ────────────────────────────────────────────────────────────────
    try:
        from report_generator import (
            infer_region, infer_job_type,
            infer_company_type, infer_experience, infer_language,
        )
        for job in all_jobs:
            job["region"]       = infer_region(job.get("location", ""))
            job["job_type"]     = infer_job_type(job)
            job["company_type"] = infer_company_type(job)
            job["experience"]   = infer_experience(job)
            job["language"]     = infer_language(job)
    except Exception:
        print("[scanner] העשרה נכשלה:")
        traceback.print_exc()

    # ── Filter & sort ─────────────────────────────────────────────────────────
    before = len(all_jobs)
    all_jobs = [j for j in all_jobs if not _is_pure_marketing(j)]
    all_jobs = [j for j in all_jobs if (_extract_salary_max(j) or 99999) >= 15000]
    all_jobs.sort(key=_relevance, reverse=True)
    print(f"[scanner] אחרי סינון: {len(all_jobs)} משרות (סוננו {before - len(all_jobs)})")

    # ── Generate report ───────────────────────────────────────────────────────
    try:
        from report_generator import generate_report
        output_file  = os.path.join(ROOT, "job_report.html")
        scan_ts_file = os.path.join(ROOT, "last_scan.json")

        generate_report(all_jobs, output_path=output_file)

        alljobs_n  = sum(1 for j in all_jobs if j.get("source") == "AllJobs")
        drushim_n  = sum(1 for j in all_jobs if j.get("source") == "Drushim")
        linkedin_n = sum(1 for j in all_jobs if j.get("source") == "LinkedIn")

        with open(scan_ts_file, "w", encoding="utf-8") as f:
            json.dump({
                "ts": datetime.now().isoformat(),
                "count": len(all_jobs),
                "sources": {"AllJobs": alljobs_n, "Drushim": drushim_n, "LinkedIn": linkedin_n},
            }, f)

        elapsed = (datetime.now() - start).seconds
        print(f"[scanner] ══ הושלם ב-{elapsed}ש' — {len(all_jobs)} משרות "
              f"(AllJobs:{alljobs_n} Drushim:{drushim_n} LinkedIn:{linkedin_n}) ══\n")
    except Exception:
        print("[scanner] יצירת דוח נכשלה:")
        traceback.print_exc()


def _scan_loop():
    while True:
        _run_scan()
        print(f"[scanner] סריקה הבאה בעוד 8 שעות.")
        time.sleep(SCAN_INTERVAL)


# ── HTTP Server ───────────────────────────────────────────────────────────────

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        path = args[0] if args else ""
        if not any(ext in path for ext in ('.png', '.ico', '.css', '.js', '.woff')):
            super().log_message(fmt, *args)

    def do_POST(self):
        if self.path != "/push-drushim":
            self.send_response(404)
            self.end_headers()
            return

        # ── אימות טוקן ────────────────────────────────────────────────────
        token = self.headers.get("X-Sync-Token", "")
        if not SYNC_TOKEN or token != SYNC_TOKEN:
            print("[push-drushim] נדחה — טוקן שגוי")
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error":"unauthorized"}')
            return

        # ── קריאת גוף הבקשה ───────────────────────────────────────────────
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            jobs = json.loads(body.decode("utf-8"))
            if not isinstance(jobs, list):
                raise ValueError("expected a list")
        except Exception as e:
            print(f"[push-drushim] JSON שגוי: {e}")
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error":"invalid JSON"}')
            return

        # ── שמירה לקאש ────────────────────────────────────────────────────
        with open(DRUSHIM_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"ts": datetime.now().isoformat(), "jobs": jobs},
                      f, ensure_ascii=False)
        print(f"[push-drushim] קיבלנו {len(jobs)} משרות — מפעיל סריקה מחדש...")

        # ── הפעלת סריקה בסלקציה ───────────────────────────────────────────
        threading.Thread(target=_run_scan, daemon=True).start()

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(
            json.dumps({"ok": True, "received": len(jobs)}).encode()
        )


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"[server] Job Finder מתחיל על פורט {PORT}")
    _write_placeholder()

    t = threading.Thread(target=_scan_loop, daemon=True)
    t.start()

    httpd = http.server.HTTPServer(("0.0.0.0", PORT), QuietHandler)
    print(f"[server] מאזין על 0.0.0.0:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[server] עצר.")
