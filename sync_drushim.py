"""
sync_drushim.py — גורד Drushim מקומית ושולח תוצאות ל-Railway.

שימוש:
    python sync_drushim.py

משתני סביבה נדרשים (הגדר ב-.env או ישירות):
    RAILWAY_URL   — כתובת ה-Railway (לדוגמה: https://job-finder.railway.app)
    SYNC_TOKEN    — טוקן סודי (חייב להתאים למה שמוגדר ב-Railway)
"""

import json
import os
import sys

# ── טען .env אם קיים ────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv לא מותקן — ממשיך עם משתני סביבה רגילים

# ── בדיקת משתני סביבה ───────────────────────────────────────────────────────
RAILWAY_URL = os.environ.get("RAILWAY_URL", "").rstrip("/")
SYNC_TOKEN  = os.environ.get("SYNC_TOKEN", "")

if not RAILWAY_URL:
    print("שגיאה: RAILWAY_URL לא מוגדר.")
    print("הגדר אותו ב-.env או בסביבת העבודה: RAILWAY_URL=https://your-app.railway.app")
    sys.exit(1)

if not SYNC_TOKEN:
    print("שגיאה: SYNC_TOKEN לא מוגדר.")
    print("הגדר אותו ב-.env או בסביבת העבודה: SYNC_TOKEN=your-secret-token")
    sys.exit(1)

# ── גירוד ───────────────────────────────────────────────────────────────────
print("[sync] מגרד משרות מ-Drushim (מקומית)...")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scrapers.drushim import get_all_jobs  # noqa: E402

jobs = get_all_jobs()
print(f"[sync] נמצאו {len(jobs)} משרות")

if not jobs:
    print("[sync] לא נמצאו משרות — לא שולח.")
    sys.exit(0)

# ── שליחה ל-Railway ──────────────────────────────────────────────────────────
try:
    import requests
except ImportError:
    print("שגיאה: ספריית requests לא מותקנת. הרץ: pip install requests")
    sys.exit(1)

endpoint = f"{RAILWAY_URL}/push-drushim"
print(f"[sync] שולח ל-{endpoint} ...")

try:
    resp = requests.post(
        endpoint,
        data=json.dumps(jobs, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-Sync-Token": SYNC_TOKEN,
        },
        timeout=30,
    )
except requests.exceptions.RequestException as e:
    print(f"[sync] שגיאת חיבור: {e}")
    sys.exit(1)

print(f"[sync] תשובה: HTTP {resp.status_code} — {resp.text[:200]}")

if resp.status_code == 200:
    data = resp.json()
    print(f"[sync] הסנכרון הושלם! Railway קיבל {data.get('received', '?')} משרות.")
    print("[sync] Railway יבצע סריקה מחדש ויעדכן את הדוח.")
elif resp.status_code == 401:
    print("[sync] שגיאה: SYNC_TOKEN שגוי. בדוק שהטוקן זהה ב-Railway וב-.env המקומי.")
    sys.exit(1)
else:
    print(f"[sync] שגיאה בלתי צפויה (HTTP {resp.status_code})")
    sys.exit(1)
