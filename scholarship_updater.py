from datetime import date
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests
from models import Scholarship, db

# Cutoff: December 5, 2026 (automatically advances with today's date)
BASE_CUTOFF = date(2026, 12, 5)


def get_cutoff_date():
    return max(date.today(), BASE_CUTOFF)


BLOCKED_TERMS = [
    "closed",
    "expired",
    "archive",
    "previous year",
    "result",
    "merit list",
    "2020",
    "2021",
    "2022",
    "2023",
    "2024",
    "2025",
]

# Excludes government/state portal guides on indiascholarships.in/guides from the Private tab
GOVT_EXCLUDE_TERMS = [
    "nsp",
    "state scholarship",
    "minority",
    "obc",
    "sc/st",
    "sc post-matric",
    "st post-matric",
    "pm yashasvi",
    "pmss",
    "up scholarship",
    "up cm",
    "up divyangjan",
    "up purva",
    "bihar",
    "odisha",
    "kerala",
    "mahadbt",
    "karnataka",
    "ssp",
    "ap epass",
    "ts epass",
    "tamil nadu",
    "west bengal",
    "rajasthan",
    "jharkhand",
    "gujarat",
    "madhya pradesh",
    "haryana",
    "punjab",
    "chhattisgarh",
    "andhra pradesh",
    "pfms",
    "aadhaar",
    "cpgrams",
    "nodal officer",
    "commonwealth",
    "chevening",
    "daad",
    "erasmus",
]

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

# Verified active Private scholarships from Buddy4Study & IndiaScholarships (deadlines >= Dec 5, 2026)
VERIFIED_PRIVATE_SCHOLARSHIPS = [
    {
        "name": "Buddy4Study India Foundation Scholarship 2026-27 (B.Tech / B.E.)",
        "category": "Private",
        "reward": "INR 35,000 to INR 75,000",
        "eligibility": "1st/2nd year B.Tech/B.E. students, >=60% in Class 12, family income <= INR 8 Lakh",
        "deadline": "31 Dec 2026",
        "official_link": "https://www.buddy4study.com/page/buddy4study-india-foundation-scholarship",
    },
    {
        "name": "Buddy4Study College Admission Scholarship 2026-27",
        "category": "Private",
        "reward": "Up to 100% Tuition Fee Waiver",
        "eligibility": "Class 12 passed (2026 or earlier) with >=75% marks, family income <= INR 8 Lakh",
        "deadline": "31 Dec 2026",
        "official_link": "https://www.buddy4study.com/page/buddy4study-college-admission-scholarship",
    },
    {
        "name": "Reliance Foundation Undergraduate Scholarship (2026-27)",
        "category": "Private",
        "reward": "Up to INR 2,00,000 over degree duration",
        "eligibility": "1st-year UG students across streams (Merit-cum-Means + Aptitude Test)",
        "deadline": "Open (Dec 2026 / Jan 2027)",
        "official_link": "https://www.indiascholarships.in/guides",
    },
    {
        "name": "FAEA Undergraduate Scholarship 2026-27",
        "category": "Private",
        "reward": "Full Tuition Fee + Maintenance & Hostel Allowance",
        "eligibility": "Class 12 passed / 1st-year UG students in Arts, Commerce, Science, Engineering & Medical",
        "deadline": "Open (Dec 2026 / Jan 2027)",
        "official_link": "https://www.indiascholarships.in/guides",
    },
]

SCHOLARSHIP_SOURCES = [
    {
        "url": "https://scholarships.gov.in/Students",
        "category": "Government",
        "reward": "Central Govt Tuition & Stipend",
        "eligibility": "Valid NSP OTR & Scheme Criteria",
        "keywords": ["scholarship", "fellowship", "scheme", "post matric", "merit", "st", "sc", "obc", "minority"],
    },
    {
        "url": "https://ssp.postmatric.karnataka.gov.in/",
        "category": "Government",
        "reward": "Karnataka State Fee Reimbursement",
        "eligibility": "Karnataka Domicile Students",
        "keywords": ["ssp", "scholarship", "post-matric", "post matric", "fee", "welfare", "2026-27"],
    },
    {
        "url": "https://online-inspire.gov.in/",
        "category": "Government",
        "reward": "INR 80,000 / Year (DST INSPIRE)",
        "eligibility": "Top 1% Class 12 Science / B.Sc. / B.S.",
        "keywords": ["inspire", "she", "scholarship", "fellowship", "2026", "2027"],
    },
    {
        "url": "https://www.indiascholarships.in/guides",
        "category": "Private",
        "reward": "Corporate CSR / Foundation Grant (Up to INR 2 Lakh)",
        "eligibility": "UG / B.Tech / Diploma / Medical Students (Merit & Means)",
        "keywords": ["reliance foundation", "faea", "corporate csr", "private", "foundation", "csr"],
    },
    {
        "url": "https://www.buddy4study.com/scholarships",
        "category": "Private",
        "reward": "Private / Corporate Financial Aid",
        "eligibility": "School, UG & PG Students (India)",
        "keywords": ["scholarship", "fellowship", "grant", "foundation", "programme", "program", "2026", "2027"],
    },
    {
        "url": "https://scholarsbox.in/",
        "category": "Private",
        "reward": "Corporate / CSR Education Grant",
        "eligibility": "Merit & Means Criteria (India)",
        "keywords": ["scholarship", "fellowship", "grant", "foundation", "trust", "2026", "2027"],
    },
]


def extract_dates(text):
    found_dates = []
    lower = text.lower()

    for d, m, y in re.findall(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](20\d{2})\b", lower):
        try:
            found_dates.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass

    for y, m, d in re.findall(r"\b(20\d{2})[/\-.](\d{1,2})[/\-.](\d{1,2})\b", lower):
        try:
            found_dates.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass

    for d, mon, y in re.findall(r"\b(\d{1,2})[\s\-]+([a-z]{3,9})[,\s\-]+(20\d{2})\b", lower):
        if mon in MONTH_MAP:
            try:
                found_dates.append(date(int(y), MONTH_MAP[mon], int(d)))
            except ValueError:
                pass

    for mon, d, y in re.findall(r"\b([a-z]{3,9})[\s\-]+(\d{1,2})[,\s\-]+(20\d{2})\b", lower):
        if mon in MONTH_MAP:
            try:
                found_dates.append(date(int(y), MONTH_MAP[mon], int(d)))
            except ValueError:
                pass

    if not found_dates:
        for mon, y in re.findall(r"\b([a-z]{3,9})[,\s]+(20\d{2})\b", lower):
            if mon in MONTH_MAP:
                m_num = MONTH_MAP[mon]
                y_num = int(y)
                last_day = 28 if m_num == 2 else (30 if m_num in [4, 6, 9, 11] else 31)
                found_dates.append(date(y_num, m_num, last_day))

    return found_dates


def is_upcoming_scholarship(text, cutoff=None):
    if cutoff is None:
        cutoff = get_cutoff_date()

    lower = text.lower()
    if any(term in lower for term in BLOCKED_TERMS):
        return False

    dates = extract_dates(text)
    if dates and max(dates) < cutoff:
        return False

    return True


def cleanup_expired_scholarships():
    """Automatically deletes scholarships with passed deadlines from portal.db."""
    cutoff = get_cutoff_date()
    removed = 0
    for sch in Scholarship.query.all():
        if not is_upcoming_scholarship(f"{sch.name} {sch.deadline}", cutoff):
            db.session.delete(sch)
            removed += 1
    if removed:
        db.session.commit()
        print(f"Scholarship auto-cleanup: removed {removed} expired entries.")


def sync_verified_private_scholarships(cutoff):
    """Adds active Private scholarships if not expired and not already in DB."""
    added = 0
    for item in VERIFIED_PRIVATE_SCHOLARSHIPS:
        if not is_upcoming_scholarship(f"{item['name']} {item['deadline']}", cutoff):
            continue
        if not Scholarship.query.filter_by(name=item["name"]).first():
            db.session.add(Scholarship(**item))
            added += 1
    return added


def run_scholarship_scrapers(flask_app=None):
    if flask_app is None:
        from app import app as flask_app

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
    }

    cutoff = get_cutoff_date()
    added = 0
    print(f"Starting upcoming scholarship sync (cutoff: {cutoff})...")

    with flask_app.app_context():
        cleanup_expired_scholarships()
        added += sync_verified_private_scholarships(cutoff)

        for source in SCHOLARSHIP_SOURCES:
            base_url = source["url"]
            try:
                response = requests.get(base_url, headers=headers, timeout=15)
                soup = BeautifulSoup(response.text, "html.parser")
                links = soup.find_all("a", href=True)

                for link in links:
                    title = " ".join(link.text.split())
                    raw_href = link["href"]

                    if title.lower().startswith(("top scholarships", "all scholarships", "live scholarships", "read the guide")):
                        continue
                    if not (15 < len(title) < 140):
                        continue
                    if not any(kw in title.lower() for kw in source["keywords"]):
                        continue
                    if source["category"] == "Private" and any(ex in title.lower() for ex in GOVT_EXCLUDE_TERMS):
                        continue
                    if not is_upcoming_scholarship(title, cutoff):
                        continue

                    if "buddy4study.com" in base_url and "/page/" not in raw_href:
                        continue

                    detected = extract_dates(title)
                    deadline_str = (
                        max(detected).strftime("%d %b %Y")
                        if detected
                        else "Open (Dec 2026 / Jan 2027)"
                    )

                    full_link = urljoin(base_url, raw_href)
                    if not Scholarship.query.filter_by(name=title).first():
                        db.session.add(
                            Scholarship(
                                name=title,
                                category=source["category"],
                                reward=source["reward"],
                                eligibility=source["eligibility"],
                                deadline=deadline_str,
                                official_link=full_link,
                            )
                        )
                        added += 1

            except Exception as e:
                print(f"Error scraping {base_url}: {e}")

        db.session.commit()
        print(f"Scholarship sync complete! Added {added} upcoming scholarships.")


if __name__ == "__main__":
    run_scholarship_scrapers()