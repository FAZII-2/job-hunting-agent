"""Job Hunting Agent - Tool Layer.

The LLM chooses tools. Python validates and executes them.
Drafts are local and are never automatically submitted.
"""

import csv
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import requests

PROFILE = Path("profile.md")
APPLICATIONS = Path("applications")
TRACKER = APPLICATIONS / "tracker.csv"

MAX_SEARCHES = 2
MAX_RESULTS = 6
MAX_LETTER_WORDS = 150

# Each run gets its own counters.
RUN_STATE = {"searches": 0}

SKILLS = [
    "python", "machine learning", "deep learning",
    "cnn", "ann", "computer vision", "data analysis",
    "sql", "javascript", "react", "pytorch",
    "tensorflow", "git", "web development",
    "natural language processing",
]

INTERESTS = [
    "artificial intelligence", "machine learning",
    "deep learning", "computer vision",
    "data science", "web development",
    "software engineering",
]


def reset_run_state():
    """Reset per-run limits before starting a new agent run."""
    RUN_STATE["searches"] = 0


def read_profile() -> str:
    """Read the user's real skills, education, projects and career interests.

    Call this before searching. Use only facts contained in the profile.
    """
    if not PROFILE.exists():
        return "ERROR: profile.md not found."

    return PROFILE.read_text(encoding="utf-8")


def search_jobs(keyword: str) -> str:
    """Search live Himalayas jobs open to Pakistan.

    Use focused keywords. Maximum two searches per agent run.
    Do not repeat equivalent queries. Returns up to six listings.
    """
    keyword = keyword.strip()

    if not keyword or len(keyword) > 80:
        return "ERROR: Invalid search keyword."

    if RUN_STATE["searches"] >= MAX_SEARCHES:
        return "SEARCH LIMIT REACHED: Maximum two searches per run."

    RUN_STATE["searches"] += 1

    try:
        response = requests.get(
            "https://himalayas.app/jobs/api/search",
            params={"q": keyword, "country": "PK"},
            timeout=20,
        )
        response.raise_for_status()

        jobs = response.json().get("jobs", [])
        results = []

        for job in jobs:
            title = job.get("title", "Unknown title")

            if "18+" in title:
                continue

            guid = job.get("guid", "")
            url = (
                guid if guid.startswith("https://")
                else "https://himalayas.app" + guid
            )

            results.append({
                "title": title,
                "company": job.get("companyName", "Unknown"),
                "seniority": job.get("seniority") or ["Not stated"],
                "url": url,
                "description": (job.get("excerpt") or "")[:1200],
            })

            if len(results) >= MAX_RESULTS:
                break

        if not results:
            return "No jobs found for this keyword."

        return json.dumps(results, ensure_ascii=False)

    except (requests.RequestException, ValueError, KeyError) as exc:
        return f"SEARCH ERROR: {type(exc).__name__}: {exc}"


class TextExtractor(HTMLParser):
    """Extract visible page text and metadata."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.description = ""
        self.skip_depth = 0
        self.in_title = False
        self.title_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag in ("script", "style", "noscript"):
            self.skip_depth += 1

        if tag == "title":
            self.in_title = True

        if tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content", "")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip_depth:
            self.skip_depth -= 1

        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        value = data.strip()

        if not value:
            return

        if self.in_title:
            self.title_parts.append(value)

        if not self.skip_depth:
            self.parts.append(value)


def get_job_details(url: str) -> str:
    """Retrieve additional public information from a Himalayas job page.

    Only HTTPS Himalayas URLs are accepted. Extraction may be incomplete;
    the original job advertisement remains the authoritative source.
    """
    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in ("himalayas.app", "www.himalayas.app")
    ):
        return "ERROR: Only HTTPS Himalayas URLs are accepted."

    try:
        response = requests.get(
            url,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        parser = TextExtractor()
        parser.feed(response.text)

        return json.dumps({
            "url": url,
            "title": " ".join(parser.title_parts),
            "description": parser.description,
            "page_text": " ".join(parser.parts)[:7000],
            "warning": "Extraction may be incomplete. Verify the original listing."
        }, ensure_ascii=False)

    except requests.RequestException as exc:
        return json.dumps({
            "url": url,
            "error": str(exc),
            "warning": "Full job details unavailable. Do not invent requirements."
        })


def evaluate_job_match(
    job_title: str,
    company: str,
    description: str,
    seniority: str = "Not stated",
    location: str = "Not verified",
) -> str:
    """Calculate an explainable 100-point heuristic job match.

    Skills: 40 points.
    Career interests: 25 points.
    Seniority: 20 points.
    Location evidence: 15 points.

    This is a screening score, not a probability of getting hired.
    """
    profile = read_profile().lower()
    job = f"{job_title} {description}".lower()

    profile_skills = [s for s in SKILLS if s in profile]
    matched_skills = [s for s in profile_skills if s in job]

    skill_score = (
        40 * len(matched_skills) / len(profile_skills)
        if profile_skills else 0
    )

    profile_interests = [s for s in INTERESTS if s in profile]
    matched_interests = [
        s for s in profile_interests if s in job_title.lower()
    ]

    interest_score = (
        25 * len(matched_interests) / len(profile_interests)
        if profile_interests else 0
    )

    level = seniority.lower()

    if any(word in level for word in ("intern", "entry", "junior")):
        seniority_score = 20
    elif "not stated" in level:
        seniority_score = 10
    else:
        seniority_score = 0

    location_lower = location.lower()

    if "pakistan" in location_lower or "worldwide" in location_lower:
        location_score = 15
    elif "not verified" in location_lower or not location.strip():
        location_score = 5
    else:
        location_score = 0

    total = round(
        skill_score + interest_score +
        seniority_score + location_score
    )

    return json.dumps({
        "company": company,
        "job_title": job_title,
        "score": total,
        "maximum": 100,
        "breakdown": {
            "skills": round(skill_score),
            "interests": round(interest_score),
            "seniority": seniority_score,
            "location": location_score,
        },
        "matched_skills": matched_skills,
        "profile_skills": profile_skills,
        "matched_interests": matched_interests,
        "limitations": [
            "Keyword overlap does not prove skill proficiency.",
            "Seniority labels do not prove experience requirements.",
            "Read the full job listing before deciding."
        ]
    }, ensure_ascii=False)


def validate_application(
    letter: str,
    company: str,
    job_title: str,
) -> str:
    """Validate a draft's length, relevance and profile-supported skill claims.

    Warnings require human review. This is not a complete fact checker.
    """
    profile = read_profile().lower()
    text = letter.lower()
    words = len(letter.split())
    warnings = []

    if words > MAX_LETTER_WORDS:
        warnings.append(f"Letter exceeds 150 words ({words}).")

    if company.lower() not in text:
        warnings.append("Company name not mentioned.")

    if job_title.lower() not in text:
        warnings.append("Exact job title not mentioned.")

    unsupported = [
        skill for skill in SKILLS
        if re.search(r"\b" + re.escape(skill) + r"\b", text)
        and not re.search(r"\b" + re.escape(skill) + r"\b", profile)
    ]

    if unsupported:
        warnings.append(
            "Review claims not found in profile: " + ", ".join(unsupported)
        )

    return json.dumps({
        "valid": not warnings,
        "word_count": words,
        "warnings": warnings,
        "human_review_required": True,
    })


def save_application(
    company: str,
    job_title: str,
    url: str,
    letter: str,
) -> str:
    """Save a validated application draft and update the local CSV tracker.

    Never sends applications. Never overwrites existing drafts.
    """
    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in ("himalayas.app", "www.himalayas.app")
    ):
        return "ERROR: Invalid job URL."

    validation = json.loads(
        validate_application(letter, company, job_title)
    )

    if not validation["valid"]:
        return json.dumps({
            "saved": False,
            "validation": validation,
        })

    APPLICATIONS.mkdir(exist_ok=True)

    name = re.sub(
        r"[^a-z0-9]+", "-",
        f"{company} {job_title}".lower()
    ).strip("-")[:80]

    if not name:
        return "ERROR: Invalid application name."

    draft = APPLICATIONS / f"{name}.md"

    if draft.exists():
        return json.dumps({
            "saved": False,
            "reason": "Draft already exists. No file overwritten.",
            "existing_file": str(draft),
        })

    draft.write_text(letter, encoding="utf-8")

    new_tracker = not TRACKER.exists()

    with TRACKER.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        if new_tracker:
            writer.writerow([
                "date", "company", "job", "url", "status"
            ])

        writer.writerow([
            date.today().isoformat(),
            company,
            job_title,
            url,
            "draft",
        ])

    return json.dumps({
        "saved": True,
        "draft": str(draft),
        "tracker": str(TRACKER),
        "message": "Saved locally. Nothing was submitted."
    })


FUNCTIONS = {
    "read_profile": read_profile,
    "search_jobs": search_jobs,
    "get_job_details": get_job_details,
    "evaluate_job_match": evaluate_job_match,
    "validate_application": validate_application,
    "save_application": save_application,
}


def describe(name, summary, **arguments):
    """Create an LLM-readable function description and JSON schema."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": summary,
            "parameters": {
                "type": "object",
                "properties": {
                    key: {"type": "string", "description": value}
                    for key, value in arguments.items()
                },
                "required": list(arguments),
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    describe(
        "read_profile",
        "Read the user's real profile. Always call first. "
        "Never invent education, skills, projects or experience."
    ),
    describe(
        "search_jobs",
        "Search Himalayas jobs open to Pakistan. Use focused keywords. "
        "Maximum two searches per run. Do not repeat equivalent queries.",
        keyword="One or two focused job keywords."
    ),
    describe(
        "get_job_details",
        "Retrieve additional details for a shortlisted Himalayas listing. "
        "Call before final evaluation. Extraction may be incomplete.",
        url="Full HTTPS Himalayas job URL."
    ),
    describe(
        "evaluate_job_match",
        "Calculate a transparent heuristic score. Explain matched skills "
        "and limitations. Never treat the score as hiring probability.",
        job_title="Exact advertised title.",
        company="Company name.",
        description="Available job requirements and description.",
        seniority="Advertised seniority.",
        location="Advertised location and eligibility evidence."
    ),
    describe(
        "validate_application",
        "Check letter length, job title, company and profile-supported "
        "skill claims. Revise warnings before saving. Human review remains required.",
        letter="Complete application letter.",
        company="Company name.",
        job_title="Exact advertised job title."
    ),
    describe(
        "save_application",
        "Save a validated draft locally and update tracker.csv. "
        "Never submit or send. Never overwrite an existing draft.",
        company="Company name.",
        job_title="Exact advertised title.",
        url="Verified HTTPS Himalayas job URL.",
        letter="Final application letter under 150 words."
    ),
]