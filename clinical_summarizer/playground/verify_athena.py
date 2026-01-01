import requests
import json
import urllib.parse

# Config
base_url = "https://athenagpt-uat.tools.athenahealth.com"
endpoint = "/api/public/completion"
full_url = f"{base_url}{endpoint}"

headers = {
    "api-key": "8e4b9950ce392d41445b7e831632d5467ff38716cadb1989baf2bcbcc5d34f95",
    "Accept": "application/json"
}

# Query Parameters
params = {
    "model": "gpt-4o-mini-2024-07-18", # Using a standard one from the list
    "instructions": "You are a helpful assistant.",
    "message": "Hello, this is a test.",
    "temperature": 0.0
}

print(f"Sending GET request to {full_url}...")
print(f"Params: {json.dumps(params, indent=2)}")

try:
    response = requests.get(full_url, headers=headers, params=params, timeout=30)
    print(f"Status Code: {response.status_code}")
    print("Response Body:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
except Exception as e:
    print(f"Error: {e}")
