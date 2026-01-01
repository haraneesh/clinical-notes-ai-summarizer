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
