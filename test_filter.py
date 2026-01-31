import requests
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("MOYSKLAD_TOKEN")
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

def test_filter():
    url = "https://api.moysklad.ru/api/remap/1.2/entity/productionstagecompletion"
    params = {
        "limit": 1,
        "filter": "updated>=2024-01-01 00:00:00"
    }
    
    print(f"Testing filter on {url}...")
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print("✅ Success! Filter is supported.")
            data = response.json()
            print(f"Rows found: {len(data.get('rows', []))}")
            if data.get('rows'):
                print(f"First item updated: {data['rows'][0].get('updated')}")
        else:
            print("❌ Failed.")
            print(response.text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_filter()
