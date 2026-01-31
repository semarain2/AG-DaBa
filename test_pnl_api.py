"""
Тест API отчётов МойСклад для P&L
"""
import requests
import getpass

token = getpass.getpass("MoySklad API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

# Test different report endpoints
endpoints = [
    "/report/pnl",
    "/report/profit",
    "/report/profit/all",
    "/report/sales/plotseries",
    "/report/money/plotseries",
]

print("Тест API отчётов МойСклад:")
print("="*60)

for endpoint in endpoints:
    url = f"https://api.moysklad.ru/api/remap/1.2{endpoint}"
    try:
        response = requests.get(url, headers=headers, timeout=30, 
            params={"momentFrom": "2025-10-01 00:00:00", "momentTo": "2025-10-31 23:59:59"})
        print(f"\n{endpoint}:")
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, dict):
                print(f"  Keys: {list(data.keys())[:5]}")
            print(f"  Sample: {str(data)[:200]}")
        else:
            print(f"  Error: {response.text[:100]}")
    except Exception as e:
        print(f"\n{endpoint}: ERROR - {e}")
