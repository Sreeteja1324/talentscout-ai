
import os
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same folder as this Python file
env_path = Path(__file__).with_name(".env")
load_dotenv(dotenv_path=env_path, override=True)

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

# Check credentials without displaying them
print("App ID loaded:", bool(APP_ID))
print("App Key loaded:", bool(APP_KEY))

if not APP_ID or not APP_KEY:
    print("ERROR: Credentials not found in .env")
    print("Check that .env is inside talentscout_ai_v2")
    raise SystemExit

url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

params = {
    "app_id": APP_ID,
    "app_key": APP_KEY,
    "what": "Python Developer",
    "where": "Hyderabad",
    "results_per_page": 10,
    "content-type": "application/json"
}

try:
    response = requests.get(url, params=params, timeout=30)

    print("Status Code:", response.status_code)

    if response.status_code != 200:
        print("API Error Details:", response.text[:1000])
    else:
        data = response.json()
        jobs = data.get("results", [])

        print("Total jobs found:", data.get("count", 0))

        for job in jobs:
            print("\n--------------------")
            print("Title:", job.get("title"))
            print("Company:", job.get("company", {}).get("display_name"))
            print("Location:", job.get("location", {}).get("display_name"))
            print("Apply:", job.get("redirect_url"))

except requests.RequestException as error:
    print("Connection Error:", error)
