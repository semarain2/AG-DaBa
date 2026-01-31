"""
Загрузка products для productionstagecompletion (выход этапов)
==============================================================
"""
import requests
import json
import time
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"
DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data")
REQUEST_DELAY = 0.15

print("""
╔══════════════════════════════════════════════════════════════╗
║     ЗАГРУЗКА PRODUCTS ДЛЯ ЭТАПОВ ПРОИЗВОДСТВА               ║
╚══════════════════════════════════════════════════════════════╝
""")

token = getpass("Token: ")
headers = {"Authorization": f"Bearer {token}", "Accept-Encoding": "gzip"}

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def api_get(endpoint, params=None, retries=5):
    for attempt in range(retries):
        try:
            time.sleep(REQUEST_DELAY)
            resp = requests.get(f"{API_BASE}{endpoint}", headers=headers, params=params, timeout=60)
            if resp.status_code == 429:
                wait = int(resp.headers.get("X-Lognex-Retry-After", 5000)) / 1000
                print(f"  Rate limit, пауза {wait:.0f}с...")
                time.sleep(wait + 2)
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < retries - 1:
                print(f"  ⚠ Retry...")
                time.sleep(5)
            else:
                raise

# Тест соединения
print("🔗 Проверка соединения...", end=" ")
api_get("/entity/employee", {"limit": 1})
print("OK\n")

# Получаем список этапов с products
print("📋 Получаем список этапов...")
query = f"""
SELECT id, name FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m`
"""
stages = [(row.id, row.name) for row in bq_client.query(query).result()]
print(f"  Найдено {len(stages)} этапов\n")

# Загружаем products для каждого этапа
print("📥 Загрузка products для этапов...")
all_products = []
count = 0

for stage_id, stage_name in stages:
    try:
        data = api_get(f"/entity/productionstagecompletion/{stage_id}/products")
        rows = data.get("rows", [])
        for row in rows:
            row["parent_id"] = stage_id
            row["parent_name"] = stage_name
            # Flatten assortment
            if "assortment" in row and "meta" in row["assortment"]:
                row["assortment"] = row["assortment"]["meta"].get("href", "")
            all_products.append(row)
        count += 1
        if count % 100 == 0:
            print(f"  {count}/{len(stages)} этапов обработано, {len(all_products)} products...")
            time.sleep(1)
    except Exception as e:
        pass

print(f"\n✓ Загружено {len(all_products)} products")

# Сохраняем
output_file = DATA_DIR / "productionstagecompletion_products.json"
with open(output_file, "w", encoding="utf-8") as f:
    json.dump(all_products, f, ensure_ascii=False, indent=2)
print(f"💾 Сохранено в {output_file}")

# Загружаем в BigQuery
if all_products:
    print("\n📤 Загрузка в BigQuery...")
    full_table = f"{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_products_2m"
    
    for attempt in range(3):
        try:
            job_config = bigquery.LoadJobConfig(
                write_disposition="WRITE_TRUNCATE", 
                autodetect=True
            )
            job = bq_client.load_table_from_json(all_products, full_table, job_config=job_config)
            job.result()
            print(f"✅ brv_productionstagecompletion_products_2m: {len(all_products)} записей")
            break
        except Exception as e:
            print(f"  ⚠ Ошибка: {e}")
            if attempt < 2:
                time.sleep(10)

print("\n" + "=" * 50)
print("✅ ГОТОВО!")
