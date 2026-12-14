# TalentScout AI – Technical Write-Up

## Architecture
TalentScout AI is a job market intelligence application built with Python, Streamlit, and LangGraph. Users enter a job role, location, seniority, workplace preference, currency, and target number of job postings. The application retrieves job data using the Adzuna API and analyzes skills, employers, and salary benchmarks.

LangGraph manages the workflow using a typed state schema. Pydantic models structure the market report. Results are displayed using Streamlit and can be exported in JSON and Markdown formats. SQLite stores saved reports.

## Human-in-the-Loop
The workflow pauses before job searching using LangGraph's `interrupt()` function. Users can approve or cancel the search. The workflow resumes using `Command(resume=...)`, with a checkpointer preserving its state.

## Failure Modes
- Missing API credentials: demo job data is used.
- Temporary API failures and timeouts: retry logic is included.
- Invalid input: required fields are validated.
- Search errors: captured in the workflow state.

## What's Next
- Add LLM-based clarification for ambiguous requests.
- Add search-result validation and retry routing.
- Integrate the jobs API as a LangChain tool.
- Support parallel analysis of larger job datasets.
- Add persistent long-term memory.

## Technology Stack
Python, Streamlit, LangGraph, Pydantic, Adzuna API, Pandas, Plotly, SQLite.

**LLM Provider:** None currently. Analysis is rule-based.
