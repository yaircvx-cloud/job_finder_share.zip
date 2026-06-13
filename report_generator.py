import hashlib
import json
import re
from datetime import date as _date, datetime


# ── LinkedIn search links ─────────────────────────────────────────────────────

LINKEDIN_SEARCH_LINKS = [
    # Community / קהילה
    {"label": "Community Manager — ישראל",        "url": "https://www.linkedin.com/jobs/search/?keywords=community%20manager&location=Israel&f_TPR=r604800"},
    {"label": "מנהל/ת קהילה — ישראל",             "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%9E%D7%A0%D7%94%D7%9C%D7%AA%20%D7%A7%D7%94%D7%99%D7%9C%D7%94&location=Israel"},
    {"label": "Community Lead — ישראל",            "url": "https://www.linkedin.com/jobs/search/?keywords=community%20lead&location=Israel&f_TPR=r604800"},
    {"label": "Head of Community — ישראל",         "url": "https://www.linkedin.com/jobs/search/?keywords=head%20of%20community&location=Israel"},
    # Employee experience / חווית עובד
    {"label": "Employee Experience — ישראל",       "url": "https://www.linkedin.com/jobs/search/?keywords=employee%20experience&location=Israel"},
    {"label": "חווית עובד — ישראל",               "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%97%D7%95%D7%95%D7%99%D7%AA%20%D7%A2%D7%95%D7%91%D7%93&location=Israel"},
    {"label": "People & Culture — ישראל",          "url": "https://www.linkedin.com/jobs/search/?keywords=people%20%26%20culture&location=Israel"},
    {"label": "Culture & Engagement — ישראל",      "url": "https://www.linkedin.com/jobs/search/?keywords=culture%20engagement&location=Israel"},
    # HR
    {"label": "HR Community Manager — ישראל",      "url": "https://www.linkedin.com/jobs/search/?keywords=HR%20community%20manager&location=Israel"},
    {"label": "HRBP / שותף עסקי HR — ישראל",      "url": "https://www.linkedin.com/jobs/search/?keywords=HRBP&location=Israel"},
    {"label": "Employer Branding — ישראל",         "url": "https://www.linkedin.com/jobs/search/?keywords=employer%20branding&location=Israel"},
    {"label": "מגייס/ת — ישראל",                  "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%9E%D7%92%D7%99%D7%99%D7%A1&location=Israel"},
    # Events / אירועים
    {"label": "ניהול אירועים — ישראל",             "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%A0%D7%99%D7%94%D7%95%D7%9C%20%D7%90%D7%99%D7%A8%D7%95%D7%A2%D7%99%D7%9D&location=Israel"},
    {"label": "Event Manager — ישראל",             "url": "https://www.linkedin.com/jobs/search/?keywords=event%20manager&location=Israel"},
    # Comms / תקשורת
    {"label": "Internal Communications — ישראל",   "url": "https://www.linkedin.com/jobs/search/?keywords=internal%20communications&location=Israel"},
    {"label": "תקשורת פנים-ארגונית — ישראל",       "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%AA%D7%A7%D7%A9%D7%95%D7%A8%D7%AA%20%D7%A4%D7%A0%D7%99%D7%9D&location=Israel"},
    # Customer experience
    {"label": "Customer Experience — ישראל",       "url": "https://www.linkedin.com/jobs/search/?keywords=customer%20experience&location=Israel"},
    {"label": "חווית לקוח — ישראל",               "url": "https://www.linkedin.com/jobs/search/?keywords=%D7%97%D7%95%D7%95%D7%99%D7%AA%20%D7%9C%D7%A7%D7%95%D7%97&location=Israel"},
]

# ── CV template ───────────────────────────────────────────────────────────────

CV_TEMPLATE = {
    "title": "תבנית קורות חיים ומכתב מקדים — מנהל/ת קהילה",
    "tips": [
        {
            "section": "תקציר מקצועי (2-3 משפטים)",
            "tip": (
                "פתח/י עם ניסיון ניהול הקהילה והתשוקה שלך לבנות קהילות מעורבות. "
                "ציין/י אם יש לך רקע ב-HR או בחווית עובד.\n\n"
                "דוגמה: 'איש/אשת מקצוע מוכוון/ת קהילה עם X שנות ניסיון בבניית קהילות עובדים ולקוחות מעורבות. "
                "נלהב/ת ליצירת קשרים משמעותיים, ניהול אירועים ושיפור חווית העובד/לקוח.'"
            ),
        },
        {
            "section": "מיומנויות מרכזיות להדגשה",
            "tip": (
                "בניית קהילה ומעורבות | תכנון וביצוע אירועים | תקשורת פנים-ארגונית | "
                "תכניות חווית עובד | ניהול רשתות חברתיות | פלטפורמות קהילה (Slack, Discord, Workplace) | "
                "דיווח מבוסס נתונים | שיתוף פעולה בין-מחלקתי"
            ),
        },
        {
            "section": "ניסיון תעסוקתי — מה לכתוב",
            "tip": (
                "השתמש/י במספרים בכל מקום אפשרי.\n"
                "• 'הגדלתי קהילת העובדים מ-200 ל-800 חברים'\n"
                "• 'ארגנתי 12 אירועי חברה בשנה עם שביעות רצון של +90%'\n"
                "• 'ניהלתי מועדון לקוחות VIP של 500 חברים עם 40% שיעור מעורבות'\n\n"
                "התמקד/י בהשפעה: שימור, שיעור מעורבות, שיפור NPS, השתתפות באירועים."
            ),
        },
        {
            "section": "פתיחת מכתב מקדים",
            "tip": (
                "שלום רב,\n\n"
                "אני שמח/ה להגיש מועמדותי לתפקיד מנהל/ת קהילה ב-[שם החברה]. "
                "עם הרקע שלי ב-[חווית עובד / קהילת לקוחות / HR], "
                "אני מצטיין/ת בבניית קהילות שמרגישות מחוברות, מוערכות ומעורבות.\n\n"
                "מצורפים קורות חיים. אשמח לשוחח.\n\n"
                "בברכה,\n[שמך]"
            ),
        },
        {
            "section": "מה המגייסים מחפשים",
            "tip": (
                "1. ניסיון מוכח בניהול קהילות (עובדים או לקוחות).\n"
                "2. תכנון אירועים — מלוגיסטיקה ועד ביצוע.\n"
                "3. תקשורת כתובה חזקה בעברית ובאנגלית.\n"
                "4. חשיבה מבוססת נתונים — מדידת מעורבות ודיווח.\n"
                "5. אמפתיה ומיומנויות בין-אישיות.\n"
                "6. היכרות עם כלי קהילה: Slack, Monday.com, HiBob, Workplace."
            ),
        },
    ],
}

GOOGLE_SHEETS_INSTRUCTIONS = """
<div class="gsheets-instructions" dir="rtl">
  <h3>📋 הגדרת Google Sheets API — שלב אחר שלב</h3>

  <div class="step">
    <span class="step-num">1</span>
    <div>
      <strong>צור פרויקט ב-Google Cloud</strong><br/>
      עבור ל-<a href="https://console.cloud.google.com/" target="_blank">console.cloud.google.com</a>
      → לחץ על שם הפרויקט בפינה העליונה → <strong>New Project</strong> →
      תן שם (למשל "JobFinder") → <strong>Create</strong>.
    </div>
  </div>

  <div class="step">
    <span class="step-num">2</span>
    <div>
      <strong>הפעל את ה-APIs הנדרשים</strong><br/>
      בתפריט שמאל: <strong>APIs &amp; Services → Library</strong><br/>
      חפש <strong>"Google Sheets API"</strong> → Enable.<br/>
      חפש <strong>"Google Drive API"</strong> → Enable.
    </div>
  </div>

  <div class="step">
    <span class="step-num">3</span>
    <div>
      <strong>צור Service Account</strong><br/>
      <strong>APIs &amp; Services → Credentials → Create Credentials → Service Account</strong><br/>
      → הכנס שם (למשל "job-finder-bot") → <strong>Create and Continue</strong> → <strong>Done</strong>.
    </div>
  </div>

  <div class="step">
    <span class="step-num">4</span>
    <div>
      <strong>הורד את קובץ ה-JSON</strong><br/>
      לחץ על ה-Service Account שנוצר → לשונית <strong>Keys</strong> →
      <strong>Add Key → Create new key → JSON → Create</strong>.<br/>
      הקובץ יורד אוטומטית — שמור אותו בשם <code>credentials.json</code>
      <strong>בתיקיית הפרויקט</strong> (ליד main.py).
    </div>
  </div>

  <div class="step">
    <span class="step-num">5</span>
    <div>
      <strong>שתף את ה-Spreadsheet עם ה-Service Account</strong><br/>
      פתח את <code>credentials.json</code> ← מצא את שדה <code>"client_email"</code>
      (נראה כמו <code>job-finder@project.iam.gserviceaccount.com</code>).<br/>
      פתח את Google Sheet שלך → <strong>Share</strong> → הדבק את המייל → <strong>Editor → Send</strong>.
    </div>
  </div>

  <div class="step">
    <span class="step-num">6</span>
    <div>
      <strong>הרץ את הסקריפט</strong><br/>
      <code>python main.py --sheets "שם הגיליון שלך"</code><br/>
      אם הגיליון לא קיים — הסקריפט ייצור אותו אוטומטית.
    </div>
  </div>

  <p class="gsheets-tip">
    💡 <strong>טיפ:</strong> שמור את <code>credentials.json</code> בסוד — אל תעלה אותו ל-Git.
    הוסף <code>credentials.json</code> ל-<code>.gitignore</code>.
  </p>
</div>
"""


# ── Helpers ───────────────────────────────────────────────────────────────────

_REGION_MAP = {
    "מרכז": ["תל אביב", "תל-אביב", "תל אביב יפו", "רמת גן", "גבעתיים",
              "פתח תקווה", "ראשון לציון", "חולון", "בת ים", "אור יהודה",
              "יהוד", "לוד", "רמלה", "אזור", "בני ברק", "גבעת שמואל",
              "קרית אונו"],
    "שרון":  ["הרצליה", "כפר סבא", "רעננה", "רמת השרון", "הוד השרון",
              "נתניה", "ראש העין", "קלנסווה", "טירה", "חדרה", "בנימינה",
              "פרדס חנה", "זכרון יעקב", "קיסריה"],
    "ירושלים": ["ירושלים", "בית שמש", "מעלה אדומים", "אבו גוש"],
    "צפון":  ["חיפה", "נצרת", "עכו", "נהריה", "קרית שמונה", "טבריה",
              "עפולה", "יקנעם", "קרית", "נשר", "רמת ישי", "מגדל העמק",
              "אור עקיבא", "כרמיאל"],
    "דרום":  ["באר שבע", "אשקלון", "קרית גת", "אילת", "נתיבות", "שדרות",
              "אופקים", "דימונה", "ערד"],
    "שפלה":  ["רחובות", "נס ציונה", "גדרה", "אשדוד", "מודיעין", "יבנה",
              "גן יבנה", "קרית מלאכי"],
}


def infer_region(location: str) -> str:
    loc = location.lower()
    for region, cities in _REGION_MAP.items():
        if any(city.lower() in loc for city in cities):
            return region
    if any(kw in loc for kw in ["מספר מקומות", "ישראל", "כלל הארץ"]):
        return "כלל הארץ"
    if not location or location.strip() in ("", "ישראל", "Israel"):
        return "כלל הארץ"
    return "אחר"


def infer_job_type(job: dict) -> str:
    text = " ".join([
        job.get("title", ""),
        job.get("description", ""),
        job.get("location", ""),
    ]).lower()
    if any(kw in text for kw in ["משרה חלקית", "חצי משרה", "part time", "part-time", "חלקי"]):
        return "משרה חלקית"
    if any(kw in text for kw in ["מרחוק", "remote", "work from home", "עבודה מהבית", "home office"]):
        return "עבודה מרחוק"
    if any(kw in text for kw in ["היברידי", "hybrid", "עבודה היברידית"]):
        return "היברידי"
    return "משרה מלאה"


def infer_company_type(job: dict) -> str:
    text = " ".join([
        job.get("title", ""),
        job.get("company", ""),
        job.get("description", ""),
    ]).lower()
    if any(kw in text for kw in ["עמותה", "מלכ\"ר", "ללא כוונת רווח", "non-profit", "nonprofit", "ngo"]):
        return "עמותה"
    if any(kw in text for kw in ["ממשלת", "ממשל", "מדינת", "עיריית", "עירייה", "מועצה", "ציבורי", "government", "municipality", "public sector"]):
        return "ממשלתי/ציבורי"
    if any(kw in text for kw in ["סטארטאפ", "startup", "start-up", "סטארט-אפ"]):
        return "סטארטאפ"
    if any(kw in text for kw in ["היי-טק", "הייטק", "high-tech", "hightech", "hi-tech", "טכנולוגי", "r&d", "saas", "fintech", "medtech", "cybersecurity", "סייבר"]):
        return "היי-טק"
    if any(kw in text for kw in ["בינלאומי", "גלובל", "global", "international", "worldwide", "multinational"]):
        return "בינלאומי"
    if any(kw in text for kw in ["תאגיד", "corporation", "enterprise", "holding", "קבוצת", "גרופ"]):
        return "תאגיד"
    return "לא צוין"


def infer_experience(job: dict) -> str:
    text = " ".join([
        job.get("title", ""),
        job.get("description", ""),
        " ".join(job.get("requirements", [])),
    ]).lower()
    # 5+ years
    if any(kw in text for kw in ["5+ שנות", "5+ years", "5 שנות ניסיון", "5 years", "מעל 5", "6 שנ", "7 שנ", "8 שנ", "10 שנ", "senior", "סניור", "ותיק"]):
        return "5+ שנים"
    # 3-5 years
    if any(kw in text for kw in ["3-5 שנ", "3-5 year", "4 שנות", "4 שנ", "3 שנות ניסיון", "3 years"]):
        return "3-5 שנים"
    # 1-2 years
    if any(kw in text for kw in ["1-2 שנ", "1-2 year", "שנה-שנתיים", "2 שנות", "2 שנ", "1 שנת", "שנה אחת"]):
        return "1-2 שנים"
    # No experience
    if any(kw in text for kw in ["ללא ניסיון", "no experience", "entry level", "entry-level", "ג'וניור", "junior", "מתחיל", "בוגר/ת", "בוגר "]):
        return "ללא ניסיון"
    return "לא צוין"


def infer_language(job: dict) -> str:
    text = " ".join([
        job.get("title", ""),
        job.get("description", ""),
        " ".join(job.get("requirements", [])),
    ]).lower()
    has_english = any(kw in text for kw in ["אנגלית", "english", "native english", "fluent english"])
    has_hebrew  = any(kw in text for kw in ["עברית", "hebrew", "שפת אם עברית"])
    if has_english and has_hebrew:
        return "דו-לשוני"
    if has_english:
        return "אנגלית"
    # Default to Hebrew for Israeli job boards
    return "עברית"


def _job_id(job: dict) -> str:
    key = f"{job.get('title','')}{job.get('company','')}{job.get('source','')}"
    return hashlib.md5(key.encode()).hexdigest()[:10]


def _format_posted_date(posted_date_str) -> str:
    """Return 'פורסם ב-DD/MM/YYYY' or 'תאריך לא זמין'."""
    if not posted_date_str:
        return "תאריך לא זמין"
    try:
        d = _date.fromisoformat(posted_date_str)
        return f"פורסם ב-{d.strftime('%d/%m/%Y')}"
    except (ValueError, TypeError):
        return "תאריך לא זמין"


def _extract_salary_display(job: dict) -> str:
    """Return a salary tag string if salary is found, else empty string."""
    text = " ".join([
        job.get("title", ""),
        job.get("description", ""),
        " ".join(job.get("requirements", [])),
    ])
    m = re.search(
        r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*[-–]\s*(\d{1,3}(?:,\d{3})*|\d{4,6})\s*'
        r'(?:₪|ש"ח|שח)',
        text, re.IGNORECASE,
    )
    if m:
        return f"{m.group(1)}-{m.group(2)} ₪"
    m = re.search(
        r'(\d{1,3}(?:,\d{3})*|\d{4,6})\s*(?:₪|ש"ח|שח)',
        text, re.IGNORECASE,
    )
    if m:
        return f"{m.group(1)} ₪"
    return ""


def _source_badge(source: str) -> str:
    colors = {"AllJobs": "#0066cc", "Drushim": "#e63946", "LinkedIn": "#0077b5"}
    color = colors.get(source, "#666")
    return f'<span class="badge" style="background:{color}">{source}</span>'


# ── Report generator ──────────────────────────────────────────────────────────

def generate_report(jobs: list[dict], output_path: str = "job_report.html") -> str:
    now = datetime.now().strftime("%d/%m/%Y %H:%M")

    # Enrich each job with all inferred fields if not already set
    for job in jobs:
        if "region"       not in job:
            job["region"]       = infer_region(job.get("location", ""))
        if "job_type"     not in job:
            job["job_type"]     = infer_job_type(job)
        if "company_type" not in job:
            job["company_type"] = infer_company_type(job)
        if "experience"   not in job:
            job["experience"]   = infer_experience(job)
        if "language"     not in job:
            job["language"]     = infer_language(job)

    # Collect unique filter values
    all_regions       = sorted({j["region"]       for j in jobs})
    all_types         = sorted({j["job_type"]     for j in jobs})
    all_sources       = sorted({j["source"]       for j in jobs})
    all_company_types = sorted({j["company_type"] for j in jobs})
    all_experiences   = sorted({j["experience"]   for j in jobs})
    all_languages     = sorted({j["language"]     for j in jobs})

    region_options       = "\n".join(f'<option value="{r}">{r}</option>' for r in all_regions)
    type_options         = "\n".join(f'<option value="{t}">{t}</option>' for t in all_types)
    source_options       = "\n".join(f'<option value="{s}">{s}</option>' for s in all_sources)
    company_type_options = "\n".join(f'<option value="{c}">{c}</option>' for c in all_company_types)
    experience_options   = "\n".join(f'<option value="{e}">{e}</option>' for e in all_experiences)
    language_options     = "\n".join(f'<option value="{l}">{l}</option>' for l in all_languages)

    # Build job cards
    job_cards_html = ""
    if not jobs:
        job_cards_html = (
            "<p style='color:#888;text-align:center;padding:40px;'>"
            "לא נמצאו משרות. נסה/י להריץ שוב.</p>"
        )
    else:
        for idx, job in enumerate(jobs):
            if job.get("requirements"):
                req_items  = "".join(f"<li>{r}</li>" for r in job["requirements"])
                reqs_html  = f"<ul class='reqs'>{req_items}</ul>"
            else:
                reqs_html  = "<p class='no-reqs'>דרישות לא מוצגות — ראה עמוד המשרה המלא.</p>"

            desc         = job.get("description", "")
            desc_html    = f"<p class='desc'>{desc}</p>" if desc else ""
            region       = job.get("region", "")
            job_type     = job.get("job_type", "")
            company_type = job.get("company_type", "")
            experience   = job.get("experience", "")
            language     = job.get("language", "")
            jid          = _job_id(job)
            posted_disp  = _format_posted_date(job.get("posted_date"))
            salary_disp  = _extract_salary_display(job)

            posted_html  = f'<span class="posted-date">📅 {posted_disp}</span>'
            salary_html  = f'<span class="tag-salary">💰 {salary_disp}</span>' if salary_disp else ""

            job_cards_html += f"""
            <div class="job-card"
                 data-source="{job['source']}"
                 data-region="{region}"
                 data-type="{job_type}"
                 data-company-type="{company_type}"
                 data-experience="{experience}"
                 data-language="{language}"
                 data-job-id="{jid}"
                 data-posted-date="{job.get('posted_date', '')}"
                 data-index="{idx}">
                <div class="job-header">
                    <div style="flex:1;min-width:0;">
                        <h2 class="job-title">{job['title']}</h2>
                        <div class="job-meta">
                            <span>🏢 {job['company']}</span>
                            <span>📍 {job['location']}</span>
                            <span class="tag-region">🗺 {region}</span>
                            <span class="tag-type">⏱ {job_type}</span>
                            {_source_badge(job['source'])}
                            {salary_html}
                        </div>
                        <div class="job-meta" style="margin-top:4px;">
                            <span class="tag-company">{company_type}</span>
                            <span class="tag-exp">{experience}</span>
                            <span class="tag-lang">{language}</span>
                            {posted_html}
                        </div>
                    </div>
                    <div class="card-actions">
                        <button class="heart-btn" onclick="toggleFavorite(this,'{jid}')" title="שמור למועדפים">♡</button>
                        <a href="{job['link']}" target="_blank" class="apply-btn">צפה והגש מועמדות</a>
                    </div>
                </div>
                {desc_html}
                <div class="reqs-section">
                    <h4>דרישות התפקיד</h4>
                    {reqs_html}
                </div>
            </div>
            """

    linkedin_links_html = "".join(
        f'<a href="{lnk["url"]}" target="_blank" class="linkedin-link">{lnk["label"]}</a>'
        for lnk in LINKEDIN_SEARCH_LINKS
    )

    cv_tips_html = "".join(
        f"""<div class="tip-card"><h4>{tip['section']}</h4><pre>{tip['tip']}</pre></div>"""
        for tip in CV_TEMPLATE["tips"]
    )

    alljobs_count  = sum(1 for j in jobs if j["source"] == "AllJobs")
    drushim_count  = sum(1 for j in jobs if j["source"] == "Drushim")
    linkedin_count = sum(1 for j in jobs if j["source"] == "LinkedIn")

    html = f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>מחפש עבודה — מנהל/ת קהילה</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f4f6fb; color: #1a1a2e; }}

  /* Refresh banner */
  #refreshBanner {{
    display: none;
    position: fixed; top: 0; left: 0; right: 0; z-index: 9999;
    background: #0f3460; color: white;
    text-align: center; padding: 12px 20px;
    font-size: 1rem; font-weight: 600;
    box-shadow: 0 2px 8px rgba(0,0,0,.3);
    cursor: pointer;
  }}
  #refreshBanner:hover {{ background: #e94560; }}

  header {{
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 60%, #0f3460 100%);
    color: white; padding: 36px 40px; margin-top: 0;
  }}
  header h1 {{ font-size: 2rem; font-weight: 700; }}
  header p  {{ opacity: .75; margin-top: 6px; }}

  .container {{ max-width: 980px; margin: 0 auto; padding: 30px 20px; }}

  .section-title {{
    font-size: 1.3rem; font-weight: 700; color: #0f3460;
    margin: 36px 0 16px; padding-bottom: 8px;
    border-bottom: 2px solid #0f3460;
  }}

  /* Stats */
  .stats-bar {{
    display: flex; gap: 24px; background: white; border-radius: 10px;
    padding: 16px 24px; margin-bottom: 24px;
    box-shadow: 0 2px 6px rgba(0,0,0,.07); flex-wrap: wrap;
  }}
  .stat {{ text-align: center; min-width: 80px; }}
  .stat .num {{ font-size: 1.8rem; font-weight: 800; color: #0f3460; }}
  .stat .lbl {{ font-size: .8rem; color: #888; }}

  /* Filter bar */
  .filter-bar {{
    background: white; border-radius: 12px; padding: 18px 24px;
    margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,.08);
    display: flex; flex-wrap: wrap; gap: 14px; align-items: flex-end;
  }}
  .filter-group {{ display: flex; flex-direction: column; gap: 4px; }}
  .filter-group label {{ font-size: .8rem; font-weight: 700; color: #0f3460; }}
  .filter-group select,
  .filter-group input {{
    padding: 8px 12px; border: 1.5px solid #ddd; border-radius: 8px;
    font-size: .88rem; outline: none; min-width: 130px;
    transition: border-color .2s;
  }}
  .filter-group select:focus,
  .filter-group input:focus {{ border-color: #0f3460; }}
  .filter-group input {{ min-width: 180px; }}

  .clear-btn {{
    background: none; border: 1.5px solid #ccc; color: #666;
    padding: 8px 16px; border-radius: 8px; font-size: .85rem;
    cursor: pointer; transition: all .2s; align-self: flex-end;
  }}
  .clear-btn:hover {{ border-color: #e94560; color: #e94560; }}

  .filter-count {{
    align-self: flex-end; font-size: .88rem; color: #888;
    margin-right: auto; white-space: nowrap;
  }}
  .filter-count strong {{ color: #0f3460; }}

  /* Job cards */
  .job-card {{
    background: white; border-radius: 12px; padding: 24px;
    margin-bottom: 18px; box-shadow: 0 2px 8px rgba(0,0,0,.08);
    border-right: 4px solid #0f3460; transition: box-shadow .2s;
  }}
  .job-card:hover {{ box-shadow: 0 4px 18px rgba(0,0,0,.14); }}
  .job-card.hidden {{ display: none; }}

  .job-header {{
    display: flex; justify-content: space-between;
    align-items: flex-start; gap: 16px; flex-wrap: wrap;
  }}
  .job-title {{ font-size: 1.15rem; font-weight: 700; color: #0f3460; margin-bottom: 6px; }}
  .job-meta  {{
    display: flex; gap: 10px; font-size: .85rem;
    color: #555; flex-wrap: wrap; margin-top: 4px; align-items: center;
  }}

  .badge {{
    color: white; border-radius: 4px; padding: 2px 8px;
    font-size: .75rem; font-weight: 600;
  }}
  .tag-region, .tag-type {{
    background: #eef2ff; color: #3730a3;
    border-radius: 4px; padding: 2px 8px; font-size: .78rem; font-weight: 600;
  }}
  .tag-type    {{ background: #f0fdf4; color: #166534; }}
  .tag-company {{ background: #fff7ed; color: #9a3412; border-radius: 4px; padding: 2px 8px; font-size: .78rem; font-weight: 600; }}
  .tag-exp     {{ background: #fdf4ff; color: #6b21a8; border-radius: 4px; padding: 2px 8px; font-size: .78rem; font-weight: 600; }}
  .tag-lang    {{ background: #f0f9ff; color: #0c4a6e; border-radius: 4px; padding: 2px 8px; font-size: .78rem; font-weight: 600; }}

  .apply-btn {{
    background: #0f3460; color: white; text-decoration: none;
    padding: 9px 20px; border-radius: 8px; font-size: .88rem;
    font-weight: 600; white-space: nowrap; transition: background .2s;
    flex-shrink: 0;
  }}
  .apply-btn:hover {{ background: #e94560; }}

  .desc         {{ font-size: .9rem; color: #444; margin: 14px 0 10px; line-height: 1.6; }}
  .reqs-section h4 {{ font-size: .9rem; font-weight: 700; color: #0f3460; margin: 14px 0 8px; }}
  .reqs         {{ padding-right: 20px; font-size: .88rem; color: #333; line-height: 1.8; }}
  .no-reqs      {{ font-size: .85rem; color: #999; font-style: italic; }}

  /* LinkedIn */
  .linkedin-grid {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; }}
  .linkedin-link {{
    background: #0077b5; color: white; text-decoration: none;
    padding: 8px 16px; border-radius: 8px; font-size: .85rem;
    font-weight: 600; transition: background .2s;
  }}
  .linkedin-link:hover {{ background: #005582; }}

  /* CV tips */
  .tip-card {{
    background: white; border-radius: 10px; padding: 20px 24px;
    margin-bottom: 14px; box-shadow: 0 2px 6px rgba(0,0,0,.07);
    border-right: 4px solid #e94560;
  }}
  .tip-card h4 {{ font-size: 1rem; font-weight: 700; color: #e94560; margin-bottom: 10px; }}
  .tip-card pre {{
    font-family: 'Segoe UI', Arial, sans-serif; font-size: .9rem; color: #333;
    white-space: pre-wrap; word-break: break-word; line-height: 1.7;
  }}

  /* Google Sheets instructions */
  .gsheets-section {{
    background: white; border-radius: 12px; padding: 28px;
    margin-bottom: 18px; box-shadow: 0 2px 8px rgba(0,0,0,.08);
    border-right: 4px solid #34a853;
  }}
  .gsheets-section h2 {{ font-size: 1.2rem; font-weight: 700; color: #34a853; margin-bottom: 6px; }}
  .gsheets-section .sub {{ font-size: .88rem; color: #666; margin-bottom: 20px; }}

  .toggle-btn {{
    background: none; border: 1.5px solid #34a853; color: #34a853;
    padding: 7px 16px; border-radius: 8px; font-size: .85rem;
    font-weight: 600; cursor: pointer; transition: all .2s;
  }}
  .toggle-btn:hover {{ background: #34a853; color: white; }}

  .gsheets-instructions {{ padding-top: 4px; }}
  .gsheets-instructions h3 {{ font-size: 1rem; font-weight: 700; color: #34a853; margin-bottom: 16px; }}
  .step {{
    display: flex; gap: 14px; margin-bottom: 16px; align-items: flex-start;
  }}
  .step-num {{
    background: #34a853; color: white; border-radius: 50%;
    width: 28px; height: 28px; display: flex; align-items: center;
    justify-content: center; font-weight: 800; font-size: .85rem; flex-shrink: 0;
  }}
  .step a {{ color: #34a853; font-weight: 600; }}
  .step code {{
    background: #f0fdf4; padding: 1px 6px; border-radius: 4px;
    font-size: .85rem; color: #166534;
  }}
  .gsheets-tip {{
    background: #f0fdf4; border-radius: 6px; padding: 10px 14px;
    font-size: .87rem; color: #166534; margin-top: 16px;
  }}

  footer {{
    text-align: center; padding: 24px; color: #aaa;
    font-size: .82rem; margin-top: 40px;
  }}

  /* ── New features ─────────────────────────────── */

  /* Favorites tabs */
  .filter-tabs {{
    display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap;
  }}
  .filter-tab {{
    padding: 7px 18px; border-radius: 20px;
    background: #eef0f5; color: #555;
    border: 1.5px solid #ddd; cursor: pointer;
    font-size: .88rem; font-weight: 600; transition: all .2s;
  }}
  .filter-tab.active {{ background: #0f3460; color: white; border-color: #0f3460; }}
  .filter-tab .tab-count {{
    background: rgba(0,0,0,.12); border-radius: 10px;
    padding: 1px 7px; font-size: .75rem; margin-right: 5px; display: inline-block;
  }}
  .filter-tab.active .tab-count {{ background: rgba(255,255,255,.25); }}

  /* Heart / favorites */
  .heart-btn {{
    background: none; border: 1.5px solid #ddd; border-radius: 8px;
    cursor: pointer; font-size: 1.2rem; padding: 4px 10px;
    color: #bbb; transition: all .2s; line-height: 1;
  }}
  .heart-btn:hover {{ border-color: #e94560; color: #e94560; transform: scale(1.1); }}
  .heart-btn.active {{ color: #e94560; border-color: #e94560; }}

  /* Card actions */
  .card-actions {{
    display: flex; gap: 8px; align-items: center; flex-shrink: 0;
  }}

  /* Posted date */
  .posted-date {{ font-size: .76rem; color: #aaa; }}

  /* Salary tag */
  .tag-salary {{
    background: #f0fdf4; color: #166534;
    border-radius: 4px; padding: 2px 8px;
    font-size: .78rem; font-weight: 600;
  }}
</style>
</head>
<body>

<!-- Auto-refresh banner (shown when a newer scan is detected) -->
<div id="refreshBanner" onclick="location.reload()">
  🔄 סריקה חדשה הושלמה! לחץ/י לרענון הדוח
</div>

<header>
  <h1>👑 נועם המלכה שלי מחפשת עבודה — מנהלת קהילה הכי טובה בעולם</h1>
  <p>סנכרון אחרון: {now} &nbsp;|&nbsp; ישראל &nbsp;|&nbsp; עברית ואנגלית</p>
</header>

<div class="container">

  <!-- Stats -->
  <div class="stats-bar">
    <div class="stat"><div class="num">{len(jobs)}</div><div class="lbl">משרות נמצאו</div></div>
    <div class="stat"><div class="num">{alljobs_count}</div><div class="lbl">AllJobs</div></div>
    <div class="stat"><div class="num">{drushim_count}</div><div class="lbl">Drushim</div></div>
    <div class="stat"><div class="num">{linkedin_count}</div><div class="lbl">LinkedIn (Gmail)</div></div>
  </div>

  <!-- Filters -->
  <div class="section-title">📋 משרות מ-AllJobs, Drushim ו-LinkedIn</div>

  <div class="filter-tabs">
    <button class="filter-tab active" onclick="setTab('all', this)">
      כל המשרות <span class="tab-count" id="tabAllCount">{len(jobs)}</span>
    </button>
    <button class="filter-tab" onclick="setTab('favorites', this)">
      ❤️ מועדפים <span class="tab-count" id="tabFavCount">0</span>
    </button>
  </div>

  <div class="filter-bar">
    <div class="filter-group">
      <label>מקור</label>
      <select id="fSource" onchange="applyFilters()">
        <option value="">הכל</option>
        {source_options}
      </select>
    </div>
    <div class="filter-group">
      <label>אזור</label>
      <select id="fRegion" onchange="applyFilters()">
        <option value="">הכל</option>
        {region_options}
      </select>
    </div>
    <div class="filter-group">
      <label>סוג משרה</label>
      <select id="fType" onchange="applyFilters()">
        <option value="">הכל</option>
        {type_options}
      </select>
    </div>
    <div class="filter-group">
      <label>סוג חברה</label>
      <select id="fCompanyType" onchange="applyFilters()">
        <option value="">הכל</option>
        {company_type_options}
      </select>
    </div>
    <div class="filter-group">
      <label>ניסיון נדרש</label>
      <select id="fExperience" onchange="applyFilters()">
        <option value="">הכל</option>
        {experience_options}
      </select>
    </div>
    <div class="filter-group">
      <label>שפה</label>
      <select id="fLanguage" onchange="applyFilters()">
        <option value="">הכל</option>
        {language_options}
      </select>
    </div>
    <div class="filter-group">
      <label>חיפוש חופשי</label>
      <input type="text" id="fSearch" oninput="applyFilters()"
             placeholder="שם תפקיד, חברה..."/>
    </div>
    <div class="filter-group">
      <label>מיון</label>
      <select id="fSort" onchange="applyFilters()">
        <option value="relevance">רלוונטיות</option>
        <option value="date-desc">תאריך פרסום — חדש ראשון</option>
        <option value="date-asc">תאריך פרסום — ישן ראשון</option>
      </select>
    </div>
    <button class="clear-btn" onclick="clearFilters()">נקה סינון</button>
    <span class="filter-count" id="filterCount">
      מציג <strong>{len(jobs)}</strong> מתוך <strong>{len(jobs)}</strong> משרות
    </span>
  </div>

  <div id="jobList">
    {job_cards_html}
  </div>
  <p id="noResults" style="display:none;text-align:center;color:#999;padding:30px;">
    לא נמצאו משרות התואמות את הסינון. נסה/י לשנות את הפילטרים.
  </p>

  <!-- LinkedIn -->
  <div class="section-title">🔵 LinkedIn — קישורי חיפוש ישירים</div>
  <div class="linkedin-grid">
    {linkedin_links_html}
  </div>

  <!-- CV tips -->
  <div class="section-title">📄 תבנית קורות חיים ומכתב מקדים</div>
  {cv_tips_html}

</div>

<footer>
  נוצר על ידי Job Finder Bot &nbsp;&middot;&nbsp; רענן/י לקבלת משרות עדכניות
</footer>

<script>
  const TOTAL = {len(jobs)};

  // ── Helpers ───────────────────────────────────────────────────────────────
  function toggleInstructions() {{
    const el = document.getElementById('sheetsInstructions');
    el.style.display = el.style.display === 'none' ? 'block' : 'none';
  }}

  // ── Favorites ─────────────────────────────────────────────────────────────
  let currentTab = 'all';
  const FAV_KEY  = 'jobfinder_favorites_v1';

  function _loadFavSet() {{
    try {{ return new Set(JSON.parse(localStorage.getItem(FAV_KEY) || '[]')); }}
    catch {{ return new Set(); }}
  }}
  function _saveFavSet(s) {{
    localStorage.setItem(FAV_KEY, JSON.stringify([...s]));
  }}

  function toggleFavorite(btn, jobId) {{
    const card = btn.closest('[data-job-id]');
    const favs = _loadFavSet();
    if (favs.has(jobId)) {{
      favs.delete(jobId);
      btn.innerHTML = '♡';
      btn.classList.remove('active');
      if (card) card.dataset.fav = '0';
    }} else {{
      favs.add(jobId);
      btn.innerHTML = '♥';
      btn.classList.add('active');
      if (card) card.dataset.fav = '1';
    }}
    _saveFavSet(favs);
    document.getElementById('tabFavCount').textContent = favs.size;
    applyFilters();
  }}

  function setTab(tab, tabBtn) {{
    currentTab = tab;
    document.querySelectorAll('.filter-tab').forEach(b => b.classList.remove('active'));
    tabBtn.classList.add('active');
    applyFilters();
  }}

  function initFavorites() {{
    const favs = _loadFavSet();
    document.querySelectorAll('[data-job-id]').forEach(card => {{
      const id = card.dataset.jobId;
      if (favs.has(id)) {{
        card.dataset.fav = '1';
        const btn = card.querySelector('.heart-btn');
        if (btn) {{ btn.innerHTML = '♥'; btn.classList.add('active'); }}
      }} else {{
        card.dataset.fav = '0';
      }}
    }});
    document.getElementById('tabFavCount').textContent = favs.size;
    document.getElementById('tabAllCount').textContent = TOTAL;
  }}

  // ── Filters ───────────────────────────────────────────────────────────────
  function applyFilters() {{
    const src         = document.getElementById('fSource').value;
    const region      = document.getElementById('fRegion').value;
    const type        = document.getElementById('fType').value;
    const companyType = document.getElementById('fCompanyType').value;
    const experience  = document.getElementById('fExperience').value;
    const language    = document.getElementById('fLanguage').value;
    const search      = document.getElementById('fSearch').value.trim().toLowerCase();
    const sort        = document.getElementById('fSort').value;

    const list  = document.getElementById('jobList');
    const cards = Array.from(document.querySelectorAll('.job-card'));
    let visible = 0;

    cards.forEach(card => {{
      const matchTab    = currentTab !== 'favorites' || card.dataset.fav === '1';
      const matchSrc    = !src         || card.dataset.source      === src;
      const matchRegion = !region      || card.dataset.region      === region;
      const matchType   = !type        || card.dataset.type        === type;
      const matchCoType = !companyType || card.dataset.companyType === companyType;
      const matchExp    = !experience  || card.dataset.experience  === experience;
      const matchLang   = !language    || card.dataset.language    === language;
      const matchSearch = !search      || card.textContent.toLowerCase().includes(search);

      const show = matchTab && matchSrc && matchRegion && matchType &&
                   matchCoType && matchExp && matchLang && matchSearch;
      card.classList.toggle('hidden', !show);
      if (show) visible++;
    }});

    // ── Sort ────────────────────────────────────────────────────────────────
    if (sort !== 'relevance') {{
      cards.sort((a, b) => {{
        const da = a.dataset.postedDate || '';
        const db = b.dataset.postedDate || '';
        // Cards without a date sink to the bottom regardless of direction
        if (!da && !db) return 0;
        if (!da) return 1;
        if (!db) return -1;
        return sort === 'date-desc' ? db.localeCompare(da) : da.localeCompare(db);
      }});
    }} else {{
      cards.sort((a, b) => parseInt(a.dataset.index) - parseInt(b.dataset.index));
    }}
    cards.forEach(card => list.appendChild(card));

    document.getElementById('filterCount').innerHTML =
      'מציג <strong>' + visible + '</strong> מתוך <strong>' + TOTAL + '</strong> משרות';
    document.getElementById('noResults').style.display = visible === 0 ? 'block' : 'none';
  }}

  function clearFilters() {{
    ['fSource','fRegion','fType','fCompanyType','fExperience','fLanguage'].forEach(id => {{
      document.getElementById(id).value = '';
    }});
    document.getElementById('fSearch').value = '';
    document.getElementById('fSort').value = 'relevance';
    applyFilters();
  }}

  // ── Init ─────────────────────────────────────────────────────────────────
  initFavorites();

  // ── Auto-refresh: poll last_scan.json every 60s ───────────────────────────
  (function() {{
    if (location.protocol === 'file:') return;

    const PAGE_GENERATED = new Date('{now.replace("/", "-").replace(" ", "T")}').getTime() || 0;

    function checkForUpdate() {{
      fetch('/last_scan.json?_=' + Date.now())
        .then(r => r.json())
        .then(data => {{
          if (data && data.ts) {{
            const scanTs = new Date(data.ts).getTime();
            if (scanTs > PAGE_GENERATED) {{
              document.getElementById('refreshBanner').style.display = 'block';
            }}
          }}
        }})
        .catch(() => {{}});
    }}

    setTimeout(checkForUpdate, 30000);
    setInterval(checkForUpdate, 60000);
  }})();
</script>

</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    return output_path
