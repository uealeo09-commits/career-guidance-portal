from datetime import date, datetime
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests
from models import Exam, db

# Minimum cutoff date: December 5, 2026 (automatically advances with today's date)
BASE_CUTOFF = date(2026, 12, 5)


def get_cutoff_date():
    return max(date.today(), BASE_CUTOFF)


# Words that indicate old counselling rounds, archives, or non-upcoming notices
BLOCKED_TERMS = [
    "counselling",
    "counseling",
    "allotment",
    "mop-up",
    "mop up",
    "stray vacancy",
    "archive",
    "answer key",
    "score card",
    "scorecard",
    "previous year",
    "2020",
    "2021",
    "2022",
    "2023",
    "2024",
    "2025",
]

MONTH_MAP = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

SOURCES = [
    {
        "url": "https://cetonline.karnataka.gov.in/kea/",
        "category": "Government",
        "keywords": [
            "kcet",
            "pgcet",
            "dcet",
            "kea",
            "fda",
            "sda",
            "notification",
            "recruitment",
            "exam",
        ],
    },
    {
        "url": "https://nta.ac.in/NoticeBoardArchive",
        "category": "Aptitude",
        "keywords": [
            "jee",
            "neet",
            "cuet",
            "ugc",
            "net",
            "nift",
            "uceed",
            "gate",
            "exam",
            "registration",
        ],
    },
    {
        "url": "https://ssc.gov.in/",
        "category": "Recruitment",
        "keywords": [
            "cgl",
            "chsl",
            "mts",
            "gd",
            "je",
            "recruitment",
            "examination",
            "vacancy",
        ],
    },
    {
        "url": "https://www.comedk.org/",
        "category": "Private",
        "keywords": [
            "uget",
            "uni-gauge",
            "engineering",
            "exam",
            "registration",
            "notification",
        ],
    },
]


def extract_dates(text):
    """Extracts all recognizable dates from a string."""
    found_dates = []
    lower = text.lower()

    # 1. Numeric formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
    for d, m, y in re.findall(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](20\d{2})\b", lower):
        try:
            found_dates.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass

    # 2. ISO format: YYYY-MM-DD
    for y, m, d in re.findall(r"\b(20\d{2})[/\-.](\d{1,2})[/\-.](\d{1,2})\b", lower):
        try:
            found_dates.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass

    # 3. Text format: 5 Dec 2026 or 05 December 2026
    for d, mon, y in re.findall(r"\b(\d{1,2})\s+([a-z]{3,9})[,\s]+(20\d{2})\b", lower):
        if mon in MONTH_MAP:
            try:
                found_dates.append(date(int(y), MONTH_MAP[mon], int(d)))
            except ValueError:
                pass

    # 4. Text format: Dec 5, 2026 or December 05 2026
    for mon, d, y in re.findall(r"\b([a-z]{3,9})\s+(\d{1,2})[,\s]+(20\d{2})\b", lower):
        if mon in MONTH_MAP:
            try:
                found_dates.append(date(int(y), MONTH_MAP[mon], int(d)))
            except ValueError:
                pass

    # 5. Month + Year only (e.g. "Nov 2026" -> treated as last day of that month)
    if not found_dates:
        for mon, y in re.findall(r"\b([a-z]{3,9})[,\s]+(20\d{2})\b", lower):
            if mon in MONTH_MAP:
                m_num = MONTH_MAP[mon]
                y_num = int(y)
                last_day = 28 if m_num == 2 else (30 if m_num in [4, 6, 9, 11] else 31)
                found_dates.append(date(y_num, m_num, last_day))

    return found_dates


def is_upcoming_valid(text, cutoff=None):
    """Returns True only if the text is not blocked and has no passed dates."""
    if cutoff is None:
        cutoff = get_cutoff_date()

    lower = text.lower()
    if any(term in lower for term in BLOCKED_TERMS):
        return False

    dates = extract_dates(text)
    if dates and max(dates) < cutoff:
        return False

    return True


def cleanup_expired_exams():
    """Deletes any rows in portal.db with blocked terms or dates before cutoff."""
    cutoff = get_cutoff_date()
    removed = 0
    for exam in Exam.query.all():
        combined_text = f"{exam.name} {exam.deadline} {exam.exam_date}"
        if not is_upcoming_valid(combined_text, cutoff):
            db.session.delete(exam)
            removed += 1
    if removed:
        db.session.commit()
        print(f"Auto-cleanup: removed {removed} expired or old exam entries.")

FACULTYPLUS_URL = "https://www.facultyplus.com/"

def sync_facultyplus_recruitments(headers, cutoff):
    """
    Mirrors live recruitment posts from facultyplus.com into the Exam table
    under category='Recruitment'. Automatically removes any FacultyPlus row
    from portal.db once it disappears from the website.
    """
    try:
        response = requests.get(FACULTYPLUS_URL, headers=headers, timeout=6)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as e:
        print(f"Error scraping {FACULTYPLUS_URL}: {e}")
        # If the site temporarily times out, DO NOT delete existing records
        return 0, 0

    live_links = {}
    keywords = [
        "recruitment", "hiring", "vacancy", "vacancies", "faculty",
        "professor", "lecturer", "walk-in", "jrf", "srf", "research associate",
        "teaching", "instructor", "non-teaching", "fellow"
    ]

    for a_tag in soup.find_all("a", href=True):
        title = " ".join(a_tag.text.split())
        full_url = urljoin(FACULTYPLUS_URL, a_tag["href"])

        # Keep only actual FacultyPlus post links (ignore category/tag/nav pages)
        if "facultyplus.com/" not in full_url:
            continue
        if any(skip in full_url for skip in ["/category/", "/tag/", "/author/", "/page/", "#", "?"]):
            continue
        if full_url.rstrip("/") == FACULTYPLUS_URL.rstrip("/"):
            continue
        if not (20 < len(title) < 160):
            continue
        if not any(kw in title.lower() for kw in keywords):
            continue

        # Truncate to fit Exam.name column (String(150))
        live_links[full_url] = title[:148]

    # Safety check: if we got 0 links (layout change or block), skip deletion
    if not live_links:
        print("FacultyPlus returned 0 links — skipping auto-removal for safety.")
        return 0, 0

    # 1. AUTO-REMOVE notifications that are no longer on facultyplus.com
    removed = 0
    existing_fp = Exam.query.filter(Exam.official_link.like("%facultyplus.com%")).all()
    for row in existing_fp:
        if row.official_link not in live_links:
            db.session.delete(row)
            removed += 1

    # 2. AUTO-ADD new notifications found on facultyplus.com
    added = 0
    for url, title in live_links.items():
        if not Exam.query.filter_by(official_link=url).first():
            db.session.add(
                Exam(
                    name=title,
                    deadline="Check Notice",
                    exam_date="Walk-in / Ongoing",
                    category="Recruitment",
                    official_link=url,
                )
            )
            added += 1

    print(f"FacultyPlus sync: added {added}, removed {removed}.")
    return added, removed



def run_all_scrapers(flask_app=None):
    if flask_app is None:
        from app import app as flask_app

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
    }

    cutoff = get_cutoff_date()
    total_added = 0
    print(f"Starting upcoming-only sync (cutoff: {cutoff})...")

    with flask_app.app_context():
        # Step 1: Purge existing expired/old entries first
        cleanup_expired_exams()

        # Step 2: Scrape only upcoming exams, aptitude tests, and recruitments
        for source in SOURCES:
            base_url = source["url"]
            category = source["category"]
            keywords = source["keywords"]

            try:
                response = requests.get(base_url, headers=headers, timeout=6)
                soup = BeautifulSoup(response.text, "html.parser")
                links = soup.find_all("a", href=True)

                for link in links:
                    title = " ".join(link.text.split())
                    raw_href = link["href"]

                    if not (15 < len(title) < 140):
                        continue
                    if not any(kw in title.lower() for kw in keywords):
                        continue
                    if not is_upcoming_valid(title, cutoff):
                        continue

                    # Format detected date if present, otherwise mark as Upcoming
                    detected = extract_dates(title)
                    deadline_str = (
                        max(detected).strftime("%d %b %Y")
                        if detected
                        else "Upcoming (Dec 2026 / 2027)"
                    )

                    full_link = urljoin(base_url, raw_href)
                    exists = Exam.query.filter_by(name=title).first()
                    if not exists:
                        new_exam = Exam(
                            name=title,
                            deadline=deadline_str,
                            exam_date="2026-27 Cycle",
                            category=category,
                            official_link=full_link,
                        )
                        db.session.add(new_exam)
                        total_added += 1

            except Exception as e:
                print(f"Error scraping {base_url}: {e}")

        fp_added, fp_removed = sync_facultyplus_recruitments(headers, cutoff)
        total_added += fp_added
        db.session.commit()
        print(f"Sync complete! Added {total_added} upcoming exam notifications (removed {fp_removed} old FacultyPlus posts).")


if __name__ == "__main__":
    run_all_scrapers()