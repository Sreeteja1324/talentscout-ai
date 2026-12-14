
import uuid
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

from langgraph.types import Command
from agent import build_agent


# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="TalentScout AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ==================================================
# DATABASE
# ==================================================

DB_PATH = Path(__file__).with_name("talentscout_reports.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS saved_reports (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                location TEXT NOT NULL,
                created_at TEXT NOT NULL,
                data_mode TEXT,
                report_json TEXT NOT NULL,
                markdown_report TEXT
            )
        """)

        conn.commit()


def save_report(report, data_mode, markdown_report):

    report_id = str(uuid.uuid4())

    created_at = datetime.now().strftime(
        "%d %b %Y, %I:%M %p"
    )

    title = report.get("role", "Market Report")

    location = report.get("location", "Unknown")

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO saved_reports
            (id, title, location, created_at, data_mode,
             report_json, markdown_report)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            report_id,
            title,
            location,
            created_at,
            data_mode,
            json.dumps(report),
            markdown_report
        ))

        conn.commit()

    return report_id


def get_saved_reports():

    with get_connection() as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM saved_reports
            ORDER BY rowid DESC
        """).fetchall()

    return [dict(row) for row in rows]


def delete_report(report_id):

    with get_connection() as conn:

        conn.execute(
            "DELETE FROM saved_reports WHERE id = ?",
            (report_id,)
        )

        conn.commit()


def delete_all_reports():

    with get_connection() as conn:

        conn.execute("DELETE FROM saved_reports")

        conn.commit()


initialize_database()


# ==================================================
# CUSTOM UI DESIGN
# ==================================================

st.markdown("""
<style>

.stApp {
    background: #080e1c;
    color: #edf2ff;
}

.block-container {
    max-width: 1500px;
    padding: 1.5rem 3rem 3rem 3rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3, h4 {
    color: #f8fafc !important;
    font-weight: 750 !important;
}

p, label, .stMarkdown {
    color: #cbd5e1;
}

.brand-title {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -0.5px;
}

.brand-subtitle {
    color: #94a3b8;
    font-size: 13px;
    margin-top: -8px;
}

.hero {
    background: linear-gradient(120deg, #14294c, #28204d);
    border: 1px solid #405781;
    border-radius: 22px;
    padding: 38px;
    margin: 20px 0 30px 0;
    box-shadow: 0 12px 35px rgba(0,0,0,0.2);
}

.hero h1 {
    font-size: 40px;
    color: #ffffff !important;
    margin-bottom: 10px;
}

.hero p {
    color: #c3d4f5 !important;
    font-size: 16px;
    line-height: 1.7;
}

.section-title {
    color: #ffffff !important;
    font-size: 23px;
    font-weight: 750;
    padding: 15px 18px;
    margin: 25px 0 15px 0;
    background: linear-gradient(90deg, #172b4c, #111d33);
    border: 1px solid #344b70;
    border-left: 4px solid #818cf8;
    border-radius: 10px;
}

div[role="radiogroup"] {
    background: #142139;
    padding: 9px;
    border: 1px solid #334968;
    border-radius: 13px;
    gap: 8px;
}

div[role="radiogroup"] label {
    background: #1c2d49;
    border: 1px solid #354b6b;
    border-radius: 9px;
    padding: 9px 17px;
    color: #dce7fa !important;
    transition: 0.2s ease;
}

div[role="radiogroup"] label:hover {
    background: #30466b;
    border-color: #818cf8;
}

div[role="radiogroup"] label:has(input:checked) {
    background: #5148c8;
    border-color: #818cf8;
    color: #ffffff !important;
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #172640, #101b30);
    border: 1px solid #344b70;
    padding: 20px;
    border-radius: 15px;
    box-shadow: 0 5px 15px rgba(0,0,0,0.15);
    transition: 0.2s ease;
}

div[data-testid="stMetric"]:hover {
    border-color: #818cf8;
    transform: translateY(-2px);
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-weight: 750;
}

div[data-testid="stMetricLabel"] {
    color: #a9bddf !important;
}

div[data-testid="stForm"] {
    background: #111d33;
    border: 1px solid #354b6b;
    border-radius: 18px;
    padding: 25px;
    box-shadow: 0 8px 25px rgba(0,0,0,0.15);
}

.stTextInput input,
.stNumberInput input {
    background: #192942 !important;
    color: #ffffff !important;
    border: 1px solid #405779 !important;
    border-radius: 9px !important;
    min-height: 43px;
}

.stTextInput input:focus,
.stNumberInput input:focus {
    border-color: #818cf8 !important;
    box-shadow: 0 0 0 1px #818cf8 !important;
}

.stSelectbox div[data-baseweb="select"] > div {
    background: #192942 !important;
    border-color: #405779 !important;
    color: white !important;
    border-radius: 9px;
}

.stSelectbox div[data-baseweb="select"] span {
    color: white !important;
}

.stTextInput label,
.stSelectbox label,
.stSlider label,
.stNumberInput label {
    color: #dce7fa !important;
    font-weight: 600;
}

.stSlider [data-baseweb="slider"] {
    padding-top: 10px;
}

.stButton > button,
.stFormSubmitButton > button {
    border-radius: 10px;
    min-height: 46px;
    font-weight: 700;
    border: 1px solid #6366f1;
    background: #5148c8;
    color: white !important;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #7169ed;
    border-color: #a5b4fc;
    color: white !important;
    transform: translateY(-2px);
}

.stDownloadButton > button {
    border-radius: 12px;
    min-height: 58px;
    width: 100%;
    font-weight: 700;
    border: 1px solid #526b96;
    background: #1b3153;
    color: white !important;
    transition: 0.2s ease;
}

.stDownloadButton > button:hover {
    border-color: #a5b4fc;
    background: #304a76;
    color: white !important;
    transform: translateY(-2px);
}

div[data-testid="stDataFrame"] {
    border: 1px solid #354b6b;
    border-radius: 12px;
    overflow: hidden;
}

div[data-testid="stPlotlyChart"] {
    background: #111d33;
    border: 1px solid #293e5e;
    border-radius: 14px;
    padding: 10px;
}

div[data-testid="stExpander"] {
    background: #111d33;
    border: 1px solid #354b6b;
    border-radius: 12px;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

hr {
    border-color: #293b5c !important;
    margin: 25px 0;
}

.stCaption {
    color: #94a3b8 !important;
}

.footer {
    text-align: center;
    color: #8292b1;
    padding: 30px;
    font-size: 13px;
    border-top: 1px solid #263650;
    margin-top: 40px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

if "agent" not in st.session_state:
    st.session_state.agent = build_agent()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "pending" not in st.session_state:
    st.session_state.pending = False

if "result" not in st.session_state:
    st.session_state.result = None


# ==================================================
# TOP NAVIGATION
# ==================================================

logo, nav = st.columns([1, 2.5])

with logo:

    st.markdown("""
    <div class="brand-title">🎯 TalentScout AI</div>
    <div class="brand-subtitle">Talent Market Intelligence</div>
    """, unsafe_allow_html=True)

with nav:

    page = st.radio(
        "Navigation",
        ["Market Scout", "Saved Reports", "About"],
        horizontal=True,
        label_visibility="collapsed"
    )

st.divider()


# ==================================================
# HERO
# ==================================================

st.markdown("""
<div class="hero">
    <h1>Talent Market Intelligence</h1>
    <p>
        Discover hiring trends, analyze employer demand,
        identify in-demand skills and explore salary benchmarks.
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# MARKET SCOUT PAGE
# ==================================================

if page == "Market Scout":

    st.markdown(
        '<div class="section-title">🔎 Build Your Market Report</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Enter your hiring requirements to begin market research."
    )

    with st.form("market_search"):

        c1, c2 = st.columns(2)

        with c1:
            role = st.text_input(
                "Job Role",
                value="Data Analyst",
                placeholder="Example: AI Engineer"
            )

        with c2:
            location = st.text_input(
                "Location",
                value="Hyderabad",
                placeholder="Example: Bangalore"
            )

        c3, c4, c5 = st.columns(3)

        with c3:
            seniority = st.selectbox(
                "Seniority",
                ["Any", "Entry level", "Mid-level", "Senior"]
            )

        with c4:
            workplace = st.selectbox(
                "Workplace",
                ["Any", "On-site", "Hybrid", "Remote"]
            )

        with c5:
            currency = st.selectbox(
                "Currency",
                ["INR"]
            )

        target = st.slider(
            "Target Job Postings",
            min_value=10,
            max_value=50,
            value=30,
            step=5
        )

        submitted = st.form_submit_button(
            "✦  Build Market Brief",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not role.strip() or not location.strip():

            st.error("Please enter both job role and location.")

        else:

            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.pending = False
            st.session_state.result = None

            initial = {
                "role": role.strip(),
                "location": location.strip(),
                "seniority": seniority,
                "workplace": workplace,
                "currency": currency,
                "target": target
            }

            config = {
                "configurable": {
                    "thread_id": st.session_state.thread_id
                }
            }

            try:

                with st.spinner("Preparing your market search..."):

                    out = st.session_state.agent.invoke(
                        initial,
                        config=config
                    )

                st.session_state.result = out

                st.session_state.pending = bool(
                    out.get("__interrupt__")
                )

                st.rerun()

            except Exception as exc:

                st.error(f"Unable to start search: {exc}")


    # ==================================================
    # HUMAN APPROVAL
    # ==================================================

    if st.session_state.pending:

        interrupts = st.session_state.result.get(
            "__interrupt__", []
        )

        payload = interrupts[0].value if interrupts else {}

        st.divider()

        st.subheader("🛡️ Search Approval")

        st.info(
            "Review the search details before the agent retrieves postings."
        )

        a, b, c = st.columns(3)

        a.metric("Job Role", payload.get("role", ""))
        b.metric("Location", payload.get("location", ""))
        c.metric("Target Postings", payload.get("target", 30))

        st.write(
            f'**Seniority:** {payload.get("seniority", "Any")}  |  '
            f'**Workplace:** {payload.get("workplace", "Any")}'
        )

        approve, cancel = st.columns(2)

        if approve.button(
            "✓ Approve and Search",
            type="primary",
            use_container_width=True
        ):

            config = {
                "configurable": {
                    "thread_id": st.session_state.thread_id
                }
            }

            try:

                with st.spinner("Retrieving job postings..."):

                    out = st.session_state.agent.invoke(
                        Command(resume={"approved": True}),
                        config=config
                    )

                st.session_state.result = out
                st.session_state.pending = False

                st.rerun()

            except Exception as exc:

                st.error(f"Search failed: {exc}")

        if cancel.button(
            "Cancel Search",
            use_container_width=True
        ):

            config = {
                "configurable": {
                    "thread_id": st.session_state.thread_id
                }
            }

            out = st.session_state.agent.invoke(
                Command(resume={"approved": False}),
                config=config
            )

            st.session_state.result = out
            st.session_state.pending = False

            st.rerun()


    # ==================================================
    # RESULTS DASHBOARD
    # ==================================================

    result = st.session_state.result

    if (
        result
        and not st.session_state.pending
        and result.get("report")
    ):

        report = result["report"]
        mode = result.get("data_mode", "")

        st.divider()

        st.markdown(
            '<div class="section-title">📊 Market Overview</div>',
            unsafe_allow_html=True
        )

        if mode.startswith("DEMO"):

            st.warning(mode + " — Illustrative sample data.")

        elif mode == "LIVE ADZUNA DATA":

            st.success("Live job postings retrieved successfully.")

        elif mode == "LIVE API ERROR":

            st.error(
                "API Error: " + result.get("error", "Unknown error")
            )

        # KPI CARDS

        k1, k2, k3, k4 = st.columns(4)

        k1.metric(
            "Jobs Analyzed",
            report.get("jobs_analyzed", 0)
        )

        k2.metric(
            "Employers Found",
            len(report.get("employers", []))
        )

        k3.metric(
            "Skills Identified",
            len(report.get("top_skills", []))
        )

        k4.metric(
            "Confidence",
            report.get("confidence", "N/A")
        )


        # SKILLS AND SALARY

        st.divider()

        left, right = st.columns(2, gap="large")

        skills = report.get("top_skills", [])
        salary = report.get("salary", {})

        with left:

            st.subheader("🧠 In-Demand Skills")

            if skills:

                df = pd.DataFrame(skills)

                fig = px.bar(
                    df,
                    x="mentions",
                    y="skill",
                    orientation="h",
                    text="mentions",
                    template="plotly_dark",
                    color="mentions",
                    color_continuous_scale="Bluered"
                )

                fig.update_layout(
                    height=380,
                    yaxis={"categoryorder": "total ascending"},
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    showlegend=False
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info("No skill information available.")

        with right:

            st.subheader("💰 Salary Intelligence")

            if salary:

                st.metric(
                    "Median Estimated Salary",
                    f'₹{salary["median_estimate"]:,.0f}'
                )

                s1, s2 = st.columns(2)

                s1.metric(
                    "Minimum Salary",
                    f'₹{salary["min_estimate"]:,.0f}'
                )

                s2.metric(
                    "Maximum Salary",
                    f'₹{salary["max_estimate"]:,.0f}'
                )

                st.caption(
                    f'Based on {salary["sample_size"]} postings.'
                )

                st.caption(salary.get("method", ""))

            else:

                st.info(
                    "No salary ranges were provided by retrieved postings."
                )


        # EMPLOYER ANALYSIS

        st.divider()

        st.subheader("🏢 Employer Analysis")

        employers = report.get("employers", [])

        if employers:

            employer_df = pd.DataFrame({
                "Employer": employers
            })

            st.dataframe(
                employer_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No employer information available.")


        # MARKET SUMMARY

        st.divider()

        st.subheader("📈 Market Demand")

        st.write(report.get("demand_summary", ""))

        st.caption(report.get("evidence_note", ""))


        # ==================================================
        # REPORT EXPORTS
        # ==================================================

        st.divider()

        st.markdown(
            '<div class="section-title">📄 Export Your Market Report</div>',
            unsafe_allow_html=True
        )

        st.write(
            "Download your analysis in your preferred format."
        )

        skills_table = (
            "| Skill | Mentions | Posting Share |\n"
            "|---|---:|---:|\n"
            + "\n".join(
                f'| {s["skill"]} | {s["mentions"]} | {s["share_pct"]}% |'
                for s in skills
            )
            if skills
            else "No skill data available."
        )

        salary_section = (
            f'- Median estimated salary: ₹{salary["median_estimate"]:,.0f}\n'
            f'- Minimum estimated salary: ₹{salary["min_estimate"]:,.0f}\n'
            f'- Maximum estimated salary: ₹{salary["max_estimate"]:,.0f}\n'
            f'- Postings with salary data: {salary["sample_size"]}\n'
            f'- Method: {salary["method"]}'
            if salary
            else "No salary ranges were provided."
        )

        employers_text = "\n".join(
            f"- {company}" for company in employers
        ) or "No employer information available."

        markdown_report = f"""
# TalentScout AI – Market Intelligence Report

## 1. Executive Summary

**Job Role:** {report["role"]}

**Location:** {report["location"]}

**Total Job Postings Analyzed:** {report["jobs_analyzed"]}

**Distinct Employers:** {len(employers)}

**Confidence Level:** {report["confidence"]}

{report["demand_summary"]}

---

## 2. Employer Analysis

{employers_text}

---

## 3. Most Requested Skills

{skills_table}

---

## 4. Salary Insights

{salary_section}

---

## 5. Market Demand

{report["demand_summary"]}

---

## 6. Key Recommendations

- Focus on the most frequently mentioned technical skills.
- Compare your skills with the requirements in retrieved postings.
- Review available salary information.
- Explore opportunities across identified employers.

---

## 7. Evidence and Methodology

{report["evidence_note"]}

**Data Source:** {mode}

Analysis is based on retrieved job-posting titles and descriptions.
"""

        json_report = json.dumps(report, indent=2, ensure_ascii=False)

        d1, d2 = st.columns(2)

        with d1:

            st.download_button(
                "📥 Download JSON Report",
                data=json_report,
                file_name="talentscout_market_report.json",
                mime="application/json",
                use_container_width=True
            )

        with d2:

            st.download_button(
                "📄 Download Markdown Report",
                data=markdown_report,
                file_name="talentscout_market_intelligence_report.md",
                mime="text/markdown",
                use_container_width=True
            )


        # ==================================================
        # SAVE REPORT TO DATABASE
        # ==================================================

        st.divider()

        st.subheader("💾 Save This Market Report")

        st.write(
            "Save this report to your personal report history "
            "and access it whenever you return."
        )

        if st.button(
            "⭐ Save Market Report",
            type="primary",
            use_container_width=True
        ):

            try:

                save_report(
                    report,
                    mode,
                    markdown_report
                )

                st.success(
                    "Report saved successfully! "
                    "Open Saved Reports to view it later."
                )

            except Exception as exc:

                st.error(f"Unable to save report: {exc}")


# ==================================================
# SAVED REPORTS PAGE
# ==================================================

elif page == "Saved Reports":

    st.markdown(
        '<div class="section-title">📁 Your Saved Reports</div>',
        unsafe_allow_html=True
    )

    st.write(
        "View, download and manage your previously saved market reports."
    )

    try:

        saved_reports = get_saved_reports()

        if not saved_reports:

            st.info(
                "No saved reports yet. "
                "Build a market report and click Save Market Report."
            )

        else:

            # SUMMARY

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Saved Reports",
                len(saved_reports)
            )

            locations = len({
                item["location"]
                for item in saved_reports
            })

            col2.metric(
                "Locations Covered",
                locations
            )

            st.divider()

            st.subheader("📚 Report History")

            for item in saved_reports:

                report_data = json.loads(
                    item["report_json"]
                )

                with st.expander(
                    f'📊 {item["title"]} — {item["location"]} | {item["created_at"]}'
                ):

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Jobs Analyzed",
                        report_data.get("jobs_analyzed", 0)
                    )

                    c2.metric(
                        "Employers",
                        len(report_data.get("employers", []))
                    )

                    c3.metric(
                        "Confidence",
                        report_data.get("confidence", "N/A")
                    )

                    st.caption(
                        f'Data source: {item["data_mode"]}'
                    )

                    st.write(
                        report_data.get("demand_summary", "")
                    )

                    saved_skills = report_data.get(
                        "top_skills", []
                    )

                    if saved_skills:

                        st.markdown("**In-Demand Skills**")

                        st.dataframe(
                            pd.DataFrame(saved_skills),
                            use_container_width=True,
                            hide_index=True
                        )

                    saved_salary = report_data.get("salary", {})

                    if saved_salary:

                        st.markdown("**Salary Intelligence**")

                        st.write(
                            f'Median: ₹{saved_salary["median_estimate"]:,.0f}'
                        )

                        st.write(
                            f'Salary sample: {saved_salary["sample_size"]} postings'
                        )

                    st.divider()

                    download_col, delete_col = st.columns(2)

                    with download_col:

                        st.download_button(
                            "📥 Download JSON",
                            data=item["report_json"],
                            file_name=f'talentscout_{item["id"][:8]}.json',
                            mime="application/json",
                            key=f'download_json_{item["id"]}',
                            use_container_width=True
                        )

                        st.download_button(
                            "📄 Download Full Report",
                            data=item["markdown_report"] or "",
                            file_name=f'talentscout_{item["id"][:8]}.md',
                            mime="text/markdown",
                            key=f'download_md_{item["id"]}',
                            use_container_width=True
                        )

                    with delete_col:

                        if st.button(
                            "🗑️ Delete This Report",
                            key=f'delete_{item["id"]}',
                            use_container_width=True
                        ):

                            delete_report(item["id"])

                            st.success("Report deleted.")

                            st.rerun()


            # DELETE ALL

            st.divider()

            with st.expander("⚙️ Manage Saved Reports"):

                st.warning(
                    "Deleting all reports permanently removes "
                    "your saved report history."
                )

                confirm_delete = st.checkbox(
                    "I understand that all saved reports will be deleted.",
                    key="confirm_delete_all"
                )

                if st.button(
                    "Delete All Saved Reports",
                    disabled=not confirm_delete
                ):

                    delete_all_reports()

                    st.success("All saved reports deleted.")

                    st.rerun()

    except Exception as exc:

        st.error(f"Unable to load saved reports: {exc}")


# ==================================================
# ABOUT
# ==================================================

elif page == "About":

    st.title("🎯 About TalentScout AI")

    st.write("""
    TalentScout AI is an AI-powered talent market intelligence
    prototype built to analyze job postings and hiring trends.

    ### Technology Stack

    - Python
    - Streamlit
    - LangGraph
    - Pydantic
    - Adzuna Jobs API
    - Pandas
    - Plotly
    - SQLite

    ### Core Features

    - Job market research
    - Employer analysis
    - Skill demand extraction
    - Salary benchmarking
    - Human approval workflow
    - JSON and Markdown report exports
    - Persistent saved reports
    """)


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer">
    TalentScout AI · Built with Python, Streamlit and LangGraph
</div>
""", unsafe_allow_html=True)
