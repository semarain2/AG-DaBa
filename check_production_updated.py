import os
import requests
from getpass import getpass

# CONFIG
TOKEN = os.getenv("MOYSKLAD_TOKEN")
if not TOKEN:
    print("Enter Token:")
    TOKEN = getpass()

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

API_BASE = "https://api.moysklad.ru/api/remap/1.2"

def check_updated():
    endpoint = f"{API_BASE}/entity/productionstagecompletion"
    
    print("1. Fetching 1 record to check fields...")
    try:
        resp = requests.get(endpoint, headers=HEADERS, params={"limit": 1})
        resp.raise_for_status()
        data = resp.json()
        rows = data.get("rows", [])
        if not rows:
            print("❌ No rows found!")
            return
        
        row = rows[0]
        print(f"✅ Row found. ID: {row.get('id')}")
        if 'updated' in row:
            print(f"✅ Field 'updated' EXISTS! Value: {row['updated']}")
        else:
            print("❌ Field 'updated' MISSING in response!")
            print(f"Keys: {list(row.keys())}")
            
    except Exception as e:
        print(f"❌ Error fetching: {e}")
        return

    print("\n2. Testing FILTER by updated...")
    try:
        # Try filtering
        params = {
            "limit": 1,
            "filter": "updated>=2024-01-01 00:00:00"
        }
        print(f"GET {endpoint}?filter=updated>=...")
        resp = requests.get(endpoint, headers=HEADERS, params=params)
        
        if resp.status_code == 200:
            print("✅ Filter WORKED! Request successful.")
            print(f"Found: {len(resp.json().get('rows', []))}")
            if resp.json().get('rows'):
                 print(f"Sample updated: {resp.json()['rows'][0]['updated']}")
        else:
            print(f"❌ Filter FAILED. Code: {resp.status_code}")
            print(f"Response: {resp.text}")
            
    except Exception as e:
        print(f"❌ Error filtering: {e}")

if __name__ == "__main__":
    check_updated()
