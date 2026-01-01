
import requests
import os
from dotenv import load_dotenv

load_dotenv('/Users/charaneesh/RN/clinical_summarizer/.env')
api_key = os.getenv("ATHENA_API_KEY")
url_public = "https://athenagpt-uat.tools.athenahealth.com/api/public/completion"
url_converse = "https://athenagpt-uat.tools.athenahealth.com/api/converse/invoke"

headers = {
    "api-key": api_key,
    "Accept": "application/json"
}

payload = {
    "model": "gpt-4o-mini-2024-07-18",
    "instructions": "You are a tester.",
    "message": "Hello, this is a test.",
    "temperature": 0.0
}

print(f"Testing POST to {url_public} with payload in BODY (json=)...")
try:
    resp = requests.post(url_public, headers=headers, json=payload, timeout=10)
    print(f"POST Public Status: {resp.status_code}")
except Exception as e:
    print(f"POST Public Error: {e}")

print(f"\nTesting POST to {url_converse} with payload in BODY (json=)...")
try:
    # Some converse endpoints might expect a different schema, but let's try the generic one first
    resp = requests.post(url_converse, headers=headers, json=payload, timeout=10)
    print(f"POST Converse Status: {resp.status_code}")
    if resp.status_code == 200:
        print("POST Converse Successful!")
        print(resp.json())
    else:
        print(f"POST Converse Failed: {resp.text}")
except Exception as e:
    print(f"POST Converse Error: {e}")

print("\nTesting GET to Public URL (small payload)...")
try:
    resp = requests.get(url_public, headers=headers, params=payload, timeout=10)
    print(f"GET Public Status: {resp.status_code}")
except Exception as e:
    print(f"GET Public Error: {e}")
