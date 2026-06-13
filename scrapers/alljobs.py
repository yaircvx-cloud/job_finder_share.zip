import requests
import urllib.parse
import re
from bs4 import BeautifulSoup
from datetime import date as _date

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7",
}

KEYWORDS = [
    "community manager",
    "מנהלת קהילה",
    "מנהל קהילה",
    "חווית עובד",
    "חווית לקוח",
    "קהילה משאבי אנוש",
]

MAX_PAGES = 2


def search_alljobs(keyword: str) -> list[dict]:
    encoded = urllib.parse.quote(keyword)
    jobs = []
    seen_ids = set()

    for page in range(1, MAX_PAGES + 1):
        url = (
            f"https://www.alljobs.co.il/SearchResultsGuest.aspx"
            f"?freetxt={encoded}&page={page}"
        )
        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            response.encoding = "utf-8"
            soup = BeautifulSoup(response.text, "lxml")

            job_boxes = soup.select("div.job-box")
            if not job_boxes:
                break

            for box in job_boxes:
                title_el = box.select_one('a[href*="JobID="]')
                if not title_el:
                    continue

                href = title_el.get("href", "")
                job_id_match = re.search(r"JobID=(\d+)", href)
                job_id = job_id_match.group(1) if job_id_match else ""

                if job_id in seen_ids:
                    continue
                seen_ids.add(job_id)

                title = title_el.get_text(strip=True)
                if not title:
                    continue

                link = f"https://www.alljobs.co.il{href}" if href.startswith("/") else href

                company_el = box.select_one("div.T14 a") or box.select_one("div.T14")
                company = company_el.get_text(strip=True) if company_el else "N/A"

                location = "ישראל"
                if job_id:
                    body_el = box.select_one(f"#job-body-content{job_id}")
                    if body_el:
                        loc_el = body_el.select_one(
                            ".job-content-top-location, .job-content-top-location-ltr"
                        )
                        if loc_el:
                            # Extract only the city/region link texts
                            city_links = loc_el.select("a[href]")
                            if city_links:
                                location = ", ".join(
                                    a.get_text(strip=True) for a in city_links
                                )[:100]
                            else:
                                for b in loc_el.find_all("b"):
                                    b.decompose()
                                location = loc_el.get_text(strip=True)[:80] or "ישראל"

                desc = ""
                if job_id:
                    body_el = box.select_one(f"#job-body-content{job_id}")
                    if body_el:
                        body_copy = BeautifulSoup(str(body_el), "lxml")
                        for el in body_copy.select(
                            ".job-content-top-location, .job-content-top-location-ltr, "
                            ".job-regions-box, .job-types-box, .job-types-box-ltr, "
                            ".job-content-top-type, .job-content-top-type-ltr"
                        ):
                            el.decompose()
                        desc = body_copy.get_text(separator=" ", strip=True)[:500]

                # Try to extract posting date from anywhere in the box
                posted_date = None
                box_text = box.get_text(separator=" ")
                # Prefer specific date elements first
                for sel in (".T6", ".job-date", "[class*='date']", "[class*='publish']", "[class*='time']"):
                    el = box.select_one(sel)
                    if el:
                        dm = re.search(r'(\d{2})/(\d{2})/(\d{4})', el.get_text())
                        if dm:
                            try:
                                posted_date = _date(int(dm.group(3)), int(dm.group(2)), int(dm.group(1))).isoformat()
                                break
                            except ValueError:
                                pass
                # Fall back to searching the entire box text
                if not posted_date:
                    dm = re.search(r'(\d{2})/(\d{2})/(\d{4})', box_text)
                    if dm:
                        try:
                            posted_date = _date(int(dm.group(3)), int(dm.group(2)), int(dm.group(1))).isoformat()
                        except ValueError:
                            pass

                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "description": desc,
                    "requirements": extract_requirements(desc),
                    "link": link,
                    "source": "AllJobs",
                    "posted_date": posted_date,
                })

            # Check total pages
            total_pages_el = soup.find(id="hdnTotalPages")
            if total_pages_el:
                try:
                    total = int(total_pages_el.get("value", "1"))
                    if page >= total:
                        break
                except ValueError:
                    break

        except Exception as e:
            print(f"[AllJobs] Error scraping '{keyword}' page {page}: {e}")
            break

    return jobs


def extract_requirements(text: str) -> list[str]:
    lines = text.split(".") if "\n" not in text else text.split("\n")
    keywords = [
        "ניסיון", "דרישות", "השכלה", "יכולת", "כישורים",
        "experience", "required", "must", "ability", "skills",
        "תואר", "knowledge", "ידע",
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

    for keyword in KEYWORDS:
        jobs = search_alljobs(keyword)
        for job in jobs:
            key = (job["title"].lower(), job["company"].lower())
            if key not in seen_titles:
                seen_titles.add(key)
                all_jobs.append(job)

    return all_jobs
