
import os
import re
import time
import statistics
from pathlib import Path
from typing import TypedDict, Any

import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt


# ==================================================
# ENVIRONMENT
# ==================================================

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))


# ==================================================
# DATA MODELS
# ==================================================

class JobPosting(BaseModel):
    title: str
    company: str = "Not specified"
    location: str = "Not specified"
    description: str = ""
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = "INR"
    source: str = "Adzuna"


class MarketReport(BaseModel):
    role: str
    location: str
    jobs_analyzed: int
    employers: list[str] = Field(default_factory=list)
    top_skills: list[dict[str, Any]] = Field(default_factory=list)
    salary: dict[str, Any] = Field(default_factory=dict)
    demand_summary: str
    confidence: str
    evidence_note: str


class ScoutState(TypedDict, total=False):
    role: str
    location: str
    seniority: str
    workplace: str
    currency: str
    target: int
    approved: bool
    jobs: list[dict]
    report: dict
    error: str
    data_mode: str


# ==================================================
# DEMO DATA
# ==================================================

DEMO_JOBS = [
    {
        "title": "Data Analyst",
        "company": "SampleTech",
        "location": "Hyderabad",
        "description": "SQL Python Excel Power BI dashboards stakeholder communication",
        "salary_min": 450000,
        "salary_max": 700000
    },
    {
        "title": "Junior Data Analyst",
        "company": "CloudWorks",
        "location": "Hyderabad",
        "description": "SQL Excel Python Tableau reporting data cleaning",
        "salary_min": 350000,
        "salary_max": 550000
    },
    {
        "title": "Business Data Analyst",
        "company": "FinEdge",
        "location": "Hyderabad",
        "description": "Power BI SQL Python statistics communication",
        "salary_min": 500000,
        "salary_max": 850000
    },
    {
        "title": "Data Analyst Intern",
        "company": "AnalyticsLab",
        "location": "Hyderabad",
        "description": "Excel SQL Python visualization",
        "salary_min": 180000,
        "salary_max": 300000
    },
    {
        "title": "Reporting Analyst",
        "company": "Northstar",
        "location": "Hyderabad",
        "description": "Power BI Excel SQL dashboard reporting",
        "salary_min": 400000,
        "salary_max": 650000
    },
    {
        "title": "Data Quality Analyst",
        "company": "DataBridge",
        "location": "Hyderabad",
        "description": "SQL Python data validation Excel",
        "salary_min": 420000,
        "salary_max": 680000
    }
]


# ==================================================
# SKILL DATABASE
# ==================================================

SKILL_TERMS = [
    "Python",
    "SQL",
    "Excel",
    "Power BI",
    "Tableau",
    "Statistics",
    "Machine Learning",
    "Communication",
    "AWS",
    "Azure",
    "Java",
    "Spark",
    "Data Visualization",
    "ETL"
]


# ==================================================
# ADZUNA API
# ==================================================

def fetch_adzuna(role: str, location: str, target: int, currency: str):

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        return (
            DEMO_JOBS[:target],
            "DEMO DATA — add Adzuna credentials for live postings"
        )

    url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": role,
        "where": location,
        "results_per_page": min(target, 50),
        "content-type": "application/json"
    }

    max_attempts = 3
    retry_status_codes = [429, 500, 502, 503, 504]

    for attempt in range(max_attempts):

        try:
            response = requests.get(
                url,
                params=params,
                timeout=20
            )

            if response.status_code in retry_status_codes:

                if attempt < max_attempts - 1:
                    time.sleep(2 ** (attempt + 1))
                    continue

                response.raise_for_status()

            response.raise_for_status()

            raw = response.json().get("results", [])

            jobs = []

            for item in raw:

                jobs.append({
                    "title": item.get("title", "Untitled role"),

                    "company": (
                        item.get("company") or {}
                    ).get("display_name", "Not specified"),

                    "location": (
                        item.get("location") or {}
                    ).get("display_name", location),

                    "description": item.get("description", ""),

                    "salary_min": item.get("salary_min"),

                    "salary_max": item.get("salary_max"),

                    "currency": "INR",

                    "source": "Adzuna"
                })

            return jobs, "LIVE ADZUNA DATA"

        except requests.HTTPError as exc:

            status = (
                exc.response.status_code
                if exc.response is not None
                else "Unknown"
            )

            if status in retry_status_codes and attempt < max_attempts - 1:
                time.sleep(2 ** (attempt + 1))
                continue

            raise RuntimeError(
                f"Adzuna API returned HTTP {status}. Please try again later."
            ) from None

        except requests.Timeout:
            if attempt < max_attempts - 1:
                time.sleep(2 ** (attempt + 1))
                continue

            raise RuntimeError(
                "Adzuna API request timed out after multiple attempts."
            ) from None

        except requests.ConnectionError:
            if attempt < max_attempts - 1:
                time.sleep(2 ** (attempt + 1))
                continue

            raise RuntimeError(
                "Could not connect to Adzuna. Check your internet connection."
            ) from None

        except requests.RequestException:
            raise RuntimeError(
                "An error occurred while connecting to Adzuna."
            ) from None

        except ValueError:
            raise RuntimeError(
                "Adzuna returned an invalid response."
            ) from None


# ==================================================
# SKILL MATCHING
# ==================================================

def find_skill_matches(text: str):

    matched_skills = []

    text = text.lower()

    for skill in SKILL_TERMS:

        pattern = (
            r"(?<!\w)"
            + re.escape(skill.lower())
            + r"(?!\w)"
        )

        if re.search(pattern, text):
            matched_skills.append(skill)

    return matched_skills


# ==================================================
# JOB ANALYSIS
# ==================================================

def analyze_jobs(state: ScoutState):

    jobs = state.get("jobs", [])

    role = state["role"]
    location = state["location"]

    skill_counts = {}

    # Skill frequency
    for job in jobs:

        text = (
            job.get("title", "")
            + " "
            + job.get("description", "")
        )

        matched_skills = find_skill_matches(text)

        for skill in matched_skills:

            skill_counts[skill] = (
                skill_counts.get(skill, 0) + 1
            )

    top_skills = sorted(
        [
            {
                "skill": key,
                "mentions": value,
                "share_pct": round(
                    value / max(len(jobs), 1) * 100,
                    1
                )
            }
            for key, value in skill_counts.items()
        ],
        key=lambda x: x["mentions"],
        reverse=True
    )[:10]

    # Salary analysis
    salaries = []

    for job in jobs:

        lo = job.get("salary_min")
        hi = job.get("salary_max")

        if (
            isinstance(lo, (int, float))
            and isinstance(hi, (int, float))
            and lo > 0
            and hi > 0
            and hi >= lo
        ):

            salaries.append((lo + hi) / 2)

    salary = {}

    if salaries:

        salary = {
            "median_estimate": round(
                statistics.median(salaries)
            ),

            "min_estimate": round(min(salaries)),

            "max_estimate": round(max(salaries)),

            "currency": "INR",

            "sample_size": len(salaries),

            "method": (
                "Median of midpoint values from postings "
                "with valid salary ranges"
            )
        }

    # Employer analysis
    employers = sorted({
        job.get("company", "Not specified")
        for job in jobs
        if job.get("company")
    })

    # Demand summary
    demand = (
        f"Found {len(jobs)} matching postings for "
        f"{role} in {location}. "
        f"The results include {len(employers)} distinct employers."
    )

    # Confidence
    confidence = (
        "Low" if len(jobs) < 5
        else (
            "Medium" if len(jobs) < 20
            else "Higher"
        )
    )

    # Final report
    report = MarketReport(

        role=role,

        location=location,

        jobs_analyzed=len(jobs),

        # Keep all employers to maintain accurate counts
        employers=employers,

        top_skills=top_skills,

        salary=salary,

        demand_summary=demand,

        confidence=confidence,

        evidence_note=(
            f"Analysis based on {len(jobs)} retrieved job postings. "
            f"Salary statistics use {len(salaries)} postings "
            "with valid salary ranges. "
            "Skill counts represent postings containing each skill."
        )
    )

    return {
        "report": report.model_dump()
    }


# ==================================================
# REQUEST VALIDATION
# ==================================================

def validate_request(state: ScoutState):

    if not state.get("role") or not state.get("location"):

        return {
            "error": "Both job role and location are required."
        }

    return {}


# ==================================================
# HUMAN APPROVAL
# ==================================================

def human_review(state: ScoutState):

    decision = interrupt({

        "message": (
            "Please review the market-search plan "
            "before continuing."
        ),

        "role": state["role"],

        "location": state["location"],

        "target": state.get("target", 30),

        "seniority": state.get("seniority", "Any"),

        "workplace": state.get("workplace", "Any")

    })

    return {
        "approved": bool(decision.get("approved", False))
    }


# ==================================================
# SEARCH NODE
# ==================================================

def search_node(state: ScoutState):

    if not state.get("approved"):

        return {
            "error": "Search was not approved."
        }

    try:

        jobs, mode = fetch_adzuna(

            state["role"],

            state["location"],

            int(state.get("target", 30)),

            state.get("currency", "INR")

        )

        return {
            "jobs": jobs,
            "data_mode": mode
        }

    except Exception as exc:

        return {
            "jobs": [],

            "data_mode": "LIVE API ERROR",

            "error": str(exc)
        }


# ==================================================
# ROUTING
# ==================================================

def route_after_review(state: ScoutState):

    return (
        "search"
        if state.get("approved")
        else END
    )


# ==================================================
# BUILD LANGGRAPH AGENT
# ==================================================

def build_agent():

    graph = StateGraph(ScoutState)

    graph.add_node("validate", validate_request)

    graph.add_node("human_review", human_review)

    graph.add_node("search", search_node)

    graph.add_node("analyze", analyze_jobs)

    graph.add_edge(START, "validate")

    graph.add_edge("validate", "human_review")

    graph.add_conditional_edges(
        "human_review",
        route_after_review,
        {
            "search": "search",
            END: END
        }
    )

    graph.add_edge("search", "analyze")

    graph.add_edge("analyze", END)

    return graph.compile(
        checkpointer=MemorySaver()
    )
