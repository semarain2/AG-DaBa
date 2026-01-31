"""
Тест одного запроса к API - проверка правильности endpoint
"""
import requests
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

API_BASE = "https://api.moysklad.ru/api/remap/1.2"
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

token = getpass("Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

# Получаем один ID из BigQuery
print("\n1. Получаем ID из BigQuery...")
creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(project=PROJECT_ID, credentials=creds)

query = f"SELECT id FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_full` LIMIT 1"
result = list(client.query(query).result())
if not result:
    print("Нет данных в таблице!")
    exit()

task_id = result[0].id
print(f"   Task ID: {task_id}")

# Тест разных endpoints
endpoints_to_test = [
    f"/entity/productiontask/{task_id}/products",
    f"/entity/productiontask/{task_id}/productionrows",
    f"/entity/productiontask/{task_id}",  # Полная запись
]

for endpoint in endpoints_to_test:
    print(f"\n2. Тест: {endpoint}")
    try:
        url = f"{API_BASE}{endpoint}"
        response = requests.get(url, headers=headers, timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if "rows" in data:
                print(f"   ✅ Rows: {len(data['rows'])}")
                if data["rows"]:
                    print(f"   Keys: {list(data['rows'][0].keys())[:10]}")
            else:
                print(f"   ✅ Keys: {list(data.keys())[:15]}")
                # Проверяем есть ли products внутри
                if "products" in data:
                    print(f"   products: {type(data['products'])}")
                    if isinstance(data['products'], dict):
                        print(f"   products keys: {list(data['products'].keys())}")
        else:
            print(f"   ❌ Error: {response.text[:200]}")
            
    except Exception as e:
        print(f"   ❌ Exception: {e}")
