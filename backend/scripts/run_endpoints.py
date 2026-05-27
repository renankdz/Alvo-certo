import requests
import sys
import os

BASE = "http://127.0.0.1:8000"
LOGIN_URL = f"{BASE}/auth/login"
EXPORT_URL = f"{BASE}/exports/leads"

payload = {"email": "admin@alvo-certo.local", "password": "change-me-in-production"}
print("-> POST", LOGIN_URL)
try:
    r = requests.post(LOGIN_URL, json=payload, timeout=10)
except Exception as e:
    print("Login request failed:", e)
    sys.exit(1)

print("Login status:", r.status_code)
print(r.text)
if r.status_code != 200:
    sys.exit(1)

data = r.json()
access_token = data.get("access_token")
if not access_token:
    print("No access token returned")
    sys.exit(1)

headers = {"Authorization": f"Bearer {access_token}"}
filters = {"status": "novo"}
print("-> POST", EXPORT_URL)
try:
    resp = requests.post(
        EXPORT_URL, json=filters, headers=headers, stream=True, timeout=30
    )
except Exception as e:
    print("Export request failed:", e)
    sys.exit(1)

print("Export status:", resp.status_code)
if resp.status_code == 200:
    os.makedirs(os.path.join("backend", "data", "exports"), exist_ok=True)
    out = os.path.join("backend", "data", "exports", "test_leads.csv")
    with open(out, "wb") as f:
        for chunk in resp.iter_content(1024):
            if chunk:
                f.write(chunk)
    print("Saved export to", out)
else:
    print("Export error body:", resp.text)

print("Done")
