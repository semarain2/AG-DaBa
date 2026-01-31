"""
Проверка структуры ответа API прибыльности
"""
import requests
import getpass
import json

token = getpass.getpass("MoySklad API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

# Октябрь 2025
url = "https://api.moysklad.ru/api/remap/1.2/report/profit/byproduct"
params = {
    "momentFrom": "2025-10-01 00:00:00",
    "momentTo": "2025-10-31 23:59:59",
    "limit": 5
}

print("Запрос отчёта прибыльности за октябрь 2025...")
response = requests.get(url, headers=headers, params=params, timeout=60)

if response.status_code != 200:
    print(f"Ошибка: {response.status_code} - {response.text}")
else:
    data = response.json()
    
    print(f"\nМета: size={data.get('meta', {}).get('size')}")
    
    rows = data.get("rows", [])
    if rows:
        print(f"\nПример первой записи (все поля):")
        print(json.dumps(rows[0], indent=2, ensure_ascii=False))
        
        print(f"\n\nВсе числовые поля первых 5 записей:")
        for i, row in enumerate(rows[:5]):
            print(f"\n--- Запись {i+1} ---")
            assort = row.get("assortment", {})
            print(f"  Товар: {assort.get('name', 'N/A')}")
            for k, v in row.items():
                if isinstance(v, (int, float)) and k != "assortment":
                    print(f"  {k}: {v:,.2f}")
