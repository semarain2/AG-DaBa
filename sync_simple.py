"""
ПРОСТАЯ синхронизация - минимум кода, максимум надёжности
"""
import requests
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

# Получаем токен
print("Token: ", end="", flush=True)
token = getpass("")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

# BigQuery
creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

# Тест соединения
print("Тест соединения...", end=" ", flush=True)
resp = requests.get(f"{API_BASE}/entity/employee", headers=headers, params={"limit": 1}, timeout=30)
if resp.status_code != 200:
    print(f"FAIL: {resp.status_code}")
    exit(1)
print("OK")

# Получаем ID из BigQuery
print("Получаем ID из BigQuery...", end=" ", flush=True)
query = f"SELECT id FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_full`"
ids = [row.id for row in bq_client.query(query).result()]
print(f"{len(ids)} заданий")

# Загружаем products
print(f"\nЗагрузка products (это займёт время)...")
all_products = []
errors = 0

for i, task_id in enumerate(ids):
    url = f"{API_BASE}/entity/productiontask/{task_id}/products"
    
    # Retry loop
    for attempt in range(5):
        try:
            resp = requests.get(url, headers=headers, params={"limit": 1000}, timeout=30)
            if resp.status_code == 200:
                rows = resp.json().get("rows", [])
                for row in rows:
                    row["parent_id"] = task_id
                all_products.extend(rows)
                break
            elif resp.status_code == 404:
                break  # нет products
            else:
                time.sleep(5)
        except Exception as e:
            if attempt < 4:
                time.sleep(10)
            else:
                errors += 1
    
    # Прогресс
    if (i + 1) % 100 == 0:
        print(f"  {i+1}/{len(ids)} - получено {len(all_products)} products, ошибок {errors}")
    
    # Небольшая пауза
    time.sleep(0.1)

print(f"\n✓ Всего: {len(all_products)} products, ошибок: {errors}")

# Сохраняем в BigQuery
if all_products:
    print("Сохраняем в BigQuery...")
    
    # Трансформация
    transformed = []
    for row in all_products:
        tr = {"event_moment": datetime.now(timezone.utc).isoformat()}
        for k, v in row.items():
            if k == "meta":
                continue
            if isinstance(v, dict):
                tr[k] = v.get("meta", {}).get("href", json.dumps(v))
            elif isinstance(v, (list, bool)):
                tr[k] = json.dumps(v)
            else:
                tr[k] = str(v) if v is not None else ""
        transformed.append(tr)
    
    table = f"{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products"
    job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE", autodetect=True)
    job = bq_client.load_table_from_json(transformed, table, job_config=job_config)
    job.result()
    print("✅ Готово!")
else:
    print("Нет данных для сохранения")
