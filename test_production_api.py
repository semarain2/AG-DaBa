"""
Быстрый тест структуры productiontask - проверяем есть ли products внутри
"""
import requests
import json
from getpass import getpass

API_BASE = "https://api.moysklad.ru/api/remap/1.2"

token = getpass("Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

# Получаем 1 productiontask с expand
print("\n1. Checking productiontask with expand=products...")
response = requests.get(
    f"{API_BASE}/entity/productiontask", 
    headers=headers, 
    params={"limit": 1, "expand": "products"}
)
data = response.json()

if data.get("rows"):
    task = data["rows"][0]
    print(f"\nTask keys: {list(task.keys())}")
    
    # Проверяем products
    if "products" in task:
        print(f"\nproducts type: {type(task['products'])}")
        if isinstance(task['products'], dict) and 'rows' in task['products']:
            print(f"products.rows count: {len(task['products']['rows'])}")
            if task['products']['rows']:
                print(f"\nFirst product keys: {list(task['products']['rows'][0].keys())}")
        elif isinstance(task['products'], dict) and 'meta' in task['products']:
            print(f"products is a meta reference: {task['products']['meta'].get('href', '')[:80]}")
    else:
        print("No 'products' key in response")
    
    # Проверяем productionRows
    if "productionRows" in task:
        print(f"\nproductionRows type: {type(task['productionRows'])}")
        if isinstance(task['productionRows'], dict) and 'rows' in task['productionRows']:
            print(f"productionRows.rows count: {len(task['productionRows']['rows'])}")
    else:
        print("\nNo 'productionRows' key in response")
    
    # Сохраняем для анализа
    with open("task_sample.json", "w", encoding="utf-8") as f:
        json.dump(task, f, ensure_ascii=False, indent=2)
    print("\nSaved to task_sample.json")

# Теперь проверим есть ли productionrows как отдельный endpoint
print("\n2. Checking /productionrows endpoint...")
task_id = data["rows"][0]["id"]
try:
    response = requests.get(
        f"{API_BASE}/entity/productiontask/{task_id}/productionrows",
        headers=headers,
        params={"limit": 5}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        rows_data = response.json()
        print(f"productionrows count: {len(rows_data.get('rows', []))}")
        if rows_data.get("rows"):
            print(f"First row keys: {list(rows_data['rows'][0].keys())}")
    else:
        print(f"Error: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

print("\n3. Checking /products endpoint...")
try:
    response = requests.get(
        f"{API_BASE}/entity/productiontask/{task_id}/products",
        headers=headers,
        params={"limit": 5}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        prod_data = response.json()
        print(f"products count: {len(prod_data.get('rows', []))}")
        if prod_data.get("rows"):
            print(f"First product keys: {list(prod_data['rows'][0].keys())}")
            with open("products_sample.json", "w", encoding="utf-8") as f:
                json.dump(prod_data["rows"][0], f, ensure_ascii=False, indent=2)
            print("Saved to products_sample.json")
    else:
        print(f"Error: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")
