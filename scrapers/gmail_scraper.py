"""
Gmail Scraper — LinkedIn Job Alert Emails
-----------------------------------------
Connects to Gmail via OAuth2, finds LinkedIn job alert emails from the last 7 days,
and extracts job listings from them.

Setup:
  1. Go to console.cloud.google.com → your project
  2. APIs & Services → Library → enable "Gmail API"
  3. APIs & Services → Credentials → Create Credentials → OAuth client ID
     → Application type: Desktop app → Download JSON
  4. Save as gmail_credentials.json in the project folder (next to main.py)
  5. Run main.py — a browser window will open once to authorize Gmail access.
     After that, gmail_token.json is saved and no browser is needed.
"""

import os
import re
import base64

from bs4 import BeautifulSoup

# Paths relative to the project root (one level up from scrapers/)
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GMAIL_CREDENTIALS = os.path.join(_ROOT, "gmail_credentials.json")
GMAIL_TOKEN       = os.path.join(_ROOT, "gmail_token.json")

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

PRINT_PREFIX = "[Gmail]"


# ── Auth ──────────────────────────────────────────────────────────────────────

def _get_service():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(GMAIL_TOKEN):
        print(f"{PRINT_PREFIX} טוען טוקן מ-{GMAIL_TOKEN}")
        creds = Credentials.from_authorized_user_file(GMAIL_TOKEN, SCOPES)
        print(f"{PRINT_PREFIX} טוקן תקף: {creds.valid} | פג תוקף: {creds.expired}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print(f"{PRINT_PREFIX} מרענן טוקן...")
            creds.refresh(Request())
            print(f"{PRINT_PREFIX} טוקן חודש בהצלחה")
            # Save the refreshed token
            with open(GMAIL_TOKEN, "w") as f:
                f.write(creds.to_json())
        else:
            print(f"{PRINT_PREFIX} אין refresh_token — נדרשת אימות ידנית")
            flow = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS, SCOPES)
            creds = flow.run_local_server(port=0)
            with open(GMAIL_TOKEN, "w") as f:
                f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


# ── Email body extractor ──────────────────────────────────────────────────────

def _extract_html(message: dict) -> str:
    """Recursively extract the HTML body from a Gmail message payload."""
    def _walk(part: dict) -> str:
        if part.get("mimeType") == "text/html":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        for sub in part.get("parts", []):
            result = _walk(sub)
            if result:
                return result
        return ""

    return _walk(message.get("payload", {}))


# ── Job extractor ─────────────────────────────────────────────────────────────

_JOB_LINK_RE = re.compile(
    r"linkedin\.com(?:/comm)?/jobs/view/(\d+)",
    re.IGNORECASE,
)

def _parse_jobs(html: str, email_subject: str) -> list[dict]:
    """
    Parse a LinkedIn job alert email and extract job listings.
    Handles multiple LinkedIn email formats (classic and modern tracking URLs).
    """
    soup = BeautifulSoup(html, "lxml")
    jobs = []
    seen_ids = set()

    # Find all anchors whose href contains a jobs/view job ID
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "")
        m = _JOB_LINK_RE.search(href)
        if not m:
            continue

        job_id = m.group(1)
        if job_id in seen_ids:
            continue
        seen_ids.add(job_id)

        clean_url = f"https://www.linkedin.com/jobs/view/{job_id}"

        title = anchor.get_text(strip=True)
        if not title or len(title) < 3:
            # Try sibling/parent text if the anchor text isn't the title
            title = ""

        # Walk up to find a container with company + location
        company   = ""
        location  = ""
        container = anchor.parent
        for _ in range(8):
            if container is None:
                break
            texts = [
                t.strip() for t in container.find_all(string=True, recursive=True)
                if t.strip() and len(t.strip()) > 1
            ]
            skip = {"apply", "view", "easy apply", "", "save", "dismiss", "x"}
            candidates = [t for t in texts if t.lower() not in skip and t != title]
            if not title and candidates:
                title = candidates[0]
                candidates = candidates[1:]
            if candidates and not company:
                company = candidates[0]
            if len(candidates) >= 2 and not location:
                location = candidates[1]
            if title and company and location:
                break
            container = container.parent

        if not title:
            continue

        jobs.append({
            "title":        title,
            "company":      company or "N/A",
            "location":     location or "ישראל",
            "description":  f"LinkedIn job alert: {email_subject}",
            "requirements": [],
            "link":         clean_url,
            "source":       "LinkedIn",
            "posted_date":  None,
        })

    return jobs


# ── Public API ────────────────────────────────────────────────────────────────

def print_setup_instructions():
    print(f"""
{PRINT_PREFIX} gmail_credentials.json לא נמצא.

הוראות הגדרת Gmail API:

  1. עבור ל: https://console.cloud.google.com/ → הפרויקט שלך
  2. APIs & Services → Library → הפעל "Gmail API"
  3. APIs & Services → Credentials → Create Credentials → OAuth client ID
     → Application type: Desktop app → Create → Download JSON
  4. שמור את הקובץ כ: gmail_credentials.json בתיקיית הפרויקט (ליד main.py)
  5. הרץ שוב את main.py — ייפתח דפדפן לאישור חד-פעמי.
     gmail_token.json יישמר לריצות הבאות (ללא דפדפן).
""")


def get_linkedin_jobs_from_gmail(max_emails: int = 30) -> list[dict]:
    """
    Fetch LinkedIn job alert emails from Gmail and extract job listings.
    Returns empty list (with a message) if credentials are missing.
    """
    if not os.path.exists(GMAIL_CREDENTIALS):
        print(f"{PRINT_PREFIX} gmail_credentials.json לא נמצא — מדלג על Gmail.")
        return []

    print(f"{PRINT_PREFIX} מתחבר ל-Gmail...")
    try:
        service = _get_service()
    except Exception as e:
        print(f"{PRINT_PREFIX} שגיאת חיבור: {e}")
        return []

    # Search for LinkedIn job alert emails from the past 30 days
    query = "from:jobalerts-noreply@linkedin.com newer_than:30d"
    try:
        result   = service.users().messages().list(
            userId="me", q=query, maxResults=max_emails
        ).execute()
        messages = result.get("messages", [])
    except Exception as e:
        print(f"{PRINT_PREFIX} שגיאת חיפוש: {e}")
        return []

    if not messages:
        print(f"{PRINT_PREFIX} לא נמצאו התראות LinkedIn ב-7 הימים האחרונים.")
        return []

    print(f"{PRINT_PREFIX} נמצאו {len(messages)} אימיילים. מחלץ משרות...")

    all_jobs    = []
    seen_titles = set()

    for ref in messages:
        try:
            msg     = service.users().messages().get(
                userId="me", id=ref["id"], format="full"
            ).execute()
            subject = next(
                (h["value"] for h in msg.get("payload", {}).get("headers", [])
                 if h["name"].lower() == "subject"),
                ""
            )
            html    = _extract_html(msg)
            if not html:
                continue
            jobs = _parse_jobs(html, subject)
            for job in jobs:
                key = (job["title"].lower(), job["company"].lower())
                if key not in seen_titles:
                    seen_titles.add(key)
                    all_jobs.append(job)
        except Exception as e:
            print(f"{PRINT_PREFIX} שגיאה בעיבוד אימייל: {e}")

    print(f"{PRINT_PREFIX} חולצו {len(all_jobs)} משרות ייחודיות מ-Gmail.")
    return all_jobs
