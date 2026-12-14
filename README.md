# TalentScout AI

A LangGraph-powered talent market scout with a Streamlit dashboard.

## Run locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` to `.env` for live Adzuna job data. Without credentials, the app uses clearly labelled illustrative demo records.

## Architecture
Validate request → human review (`interrupt`) → job search → Pydantic market report → Streamlit visualizations.

Never commit `.env` or API keys.
