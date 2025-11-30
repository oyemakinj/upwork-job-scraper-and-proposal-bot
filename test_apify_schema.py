import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_token = os.getenv("APIFY_API_TOKEN")
# Changed actor ID to trudax~work-scraper
actor_id = "trudax~work-scraper"
url = f"https://api.apify.com/v2/acts/{actor_id}/runs?token={api_token}"

# Test 9: Try 'search' with trudax
payload = {
    "search": "test",
    "limit": 1
}

print(f"Testing payload: {payload}")
response = requests.post(url, json=payload)
print(f"Status: {response.status_code}")
print(f"Response: {response.text}")
