import random
import time
import requests
import urllib.parse
import re
from bs4 import BeautifulSoup
from datetime import date as _date

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
]

KEYWORDS = [
    "community manager",
    "מנהלת קהילה",
    "מנהל קהילה",
    "חווית עובד",
    "חווית לקוח",
    "קהילה משאבי אנוש",
]

MAX_PAGES = 3
MAX_RETRIES = 3


def _make_session() -> requests.Session:
    """Create a session that mimics a real browser visit to drushim.co.il."""
    session = requests.Session()
    ua = random.choice(_USER_AGENTS)
    session.headers.update({
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    })
    try:
        session.get("https://www.drushim.co.il/", timeout=15)
        print("[Drushim] session initialized with homepage cookies")
    except Exception as e:
        print(f"[Drushim] homepage init failed (continuing anyway): {e}")
    return session


def strip_html(html_text: str) -> str:
    if not html_text:
        return ""
    soup = BeautifulSoup(html_text, "lxml")
    return soup.get_text(separator=" ", strip=True)


def search_drushim(keyword: str, session: requests.Session = None) -> list[dict]:
    if session is None:
        session = _make_session()
    encoded = urllib.parse.quote(keyword)
    jobs = []
    seen_ids = set()

    for page in range(1, MAX_PAGES + 1):
        url = (
            f"https://www.drushim.co.il/api/jobs/search"
            f"?searchterm={encoded}&pageNumber={page}"
        )
        data = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                api_headers = {
                    "Accept": "application/json, text/plain, */*",
                    "Referer": f"https://www.drushim.co.il/jobs/search/?q={encoded}",
                    "X-Requested-With": "XMLHttpRequest",
                }
                response = session.get(url, headers=api_headers, timeout=15)
                response.encoding = "utf-8"

                ct = response.headers.get("content-type", "")
                if response.status_code == 403 or ("json" not in ct and "javascript" not in ct):
                    print(f"[Drushim] attempt {attempt}/{MAX_RETRIES} — "
                          f"HTTP {response.status_code} | ct: {ct!r} | "
                          f"preview: {response.text[:80]!r}")
                    if attempt < MAX_RETRIES:
                        # Rotate UA and wait before retry
                        session.headers["User-Agent"] = random.choice(_USER_AGENTS)
                        time.sleep(2 * attempt)
                        continue
                    break  # all retries exhausted

                data = response.json()
                break  # success

            except Exception as e:
                print(f"[Drushim] attempt {attempt}/{MAX_RETRIES} exception: {e}")
                if attempt < MAX_RETRIES:
                    time.sleep(2 * attempt)

        if data is None:
            break  # could not get valid data for this page, stop keyword search

        result_list = data.get("ResultList", [])
        if not result_list:
            break

        for item in result_list:
            job_code = item.get("Code")
            if not job_code or job_code in seen_ids:
                continue
            seen_ids.add(job_code)

            content = item.get("JobContent", {})
            company_data = item.get("Company", {})
            job_info = item.get("JobInfo", {})

            title = content.get("Name", "N/A")
            if not title or title == "N/A":
                continue

            company = company_data.get("CompanyDisplayName") or company_data.get("NameInHebrew", "N/A")
            company = company.strip()

            regions = content.get("Regions", [])
            location = ", ".join(r["NameInHebrew"] for r in regions) if regions else "ישראל"

            description = strip_html(content.get("Description", ""))[:500]
            requirements_raw = strip_html(content.get("Requirements", ""))

            link_path = job_info.get("Link", "")
            link = f"https://www.drushim.co.il{link_path}" if link_path else ""

            # Extract posting date — try every plausible field name
            posted_date = None
            raw_date = (
                item.get("PublishDate") or item.get("CreatedDate") or
                item.get("Date") or item.get("JobDate") or
                item.get("PostDate") or item.get("DatePublished") or
                job_info.get("PublishDate") or job_info.get("CreatedDate") or
                job_info.get("Date") or job_info.get("PostDate") or
                content.get("PublishDate") or content.get("CreatedDate") or
                content.get("Date") or content.get("PostDate")
            )
            if raw_date:
                dm = re.search(r'(\d{4})-(\d{2})-(\d{2})', str(raw_date))
                if dm:
                    try:
                        posted_date = _date(int(dm.group(1)), int(dm.group(2)), int(dm.group(3))).isoformat()
                    except ValueError:
                        pass

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "description": description,
                "requirements": extract_requirements(requirements_raw),
                "link": link,
                "source": "Drushim",
                "posted_date": posted_date,
            })

        total_pages = data.get("TotalPagesNumber", 1)
        if page >= total_pages:
            break

    return jobs


def extract_requirements(text: str) -> list[str]:
    if not text:
        return []
    lines = text.split(".") if "\n" not in text else text.split("\n")
    keywords = [
        "ניסיון", "דרישות", "השכלה", "יכולת", "כישורים",
        "experience", "required", "must", "ability", "skills",
        "תואר", "knowledge", "ידע", "חובה", "יתרון",
    ]
    requirements = []
    for line in lines:
        line = line.strip()
        if line and any(kw.lower() in line.lower() for kw in keywords):
            requirements.append(line)
    return requirements[:6]


def get_all_jobs() -> list[dict]:
    all_jobs = []
    seen_titles = set()
    session = _make_session()

    for keyword in KEYWORDS:
        jobs = search_drushim(keyword, session=session)
        for job in jobs:
            key = (job["title"].lower(), job["company"].lower())
            if key not in seen_titles:
                seen_titles.add(key)
                all_jobs.append(job)

    return all_jobs
