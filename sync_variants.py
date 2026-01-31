"""
Загрузка справочника variant (модификации) для обогащения production данных
============================================================================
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

print("""
╔══════════════════════════════════════════════════════════════╗
║     ЗАГРУЗКА СПРАВОЧНИКА VARIANT (модификации)               ║
╚══════════════════════════════════════════════════════════════╝
""")

token = getpass("Token: ")
headers = {"Authorization": f"Bearer {token}", "Accept-Encoding": "gzip"}

# BigQuery
creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def api_get(endpoint, params=None, retries=5):
    for attempt in range(retries):
        try:
            time.sleep(0.2)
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
                time.sleep(10)
            else:
                raise

# Тест
print("🔗 Проверка соединения...", end=" ")
api_get("/entity/employee", {"limit": 1})
print("OK\n")

# 1. Собираем уникальные ID variant из materials
print("📋 Сбор уникальных variant ID из materials...")
query = f"""
SELECT DISTINCT 
  REGEXP_EXTRACT(assortment, r'/variant/([a-f0-9-]+)') as variant_id
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials_2m`
WHERE assortment LIKE '%/variant/%'
"""
result = bq_client.query(query).result()
material_variant_ids = set(row.variant_id for row in result if row.variant_id)
print(f"  Найдено {len(material_variant_ids)} уникальных variant в materials")

# 2. Из products 
print("📋 Сбор уникальных variant ID из products...")
query = f"""
SELECT DISTINCT 
  REGEXP_EXTRACT(assortment, r'/variant/([a-f0-9-]+)') as variant_id
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products_2m`
WHERE assortment LIKE '%/variant/%'
"""
result = bq_client.query(query).result()
product_variant_ids = set(row.variant_id for row in result if row.variant_id)
print(f"  Найдено {len(product_variant_ids)} уникальных variant в products")

# Объединяем
all_variant_ids = material_variant_ids | product_variant_ids
print(f"\n📦 Всего уникальных variant: {len(all_variant_ids)}")

# Загружаем данные variant
print("\n📥 Загрузка данных variant...")
variants_data = []
total = len(all_variant_ids)
ids_list = list(all_variant_ids)

for i, vid in enumerate(ids_list):
    try:
        data = api_get(f"/entity/variant/{vid}")
        variants_data.append({
            "id": vid,
            "name": data.get("name", ""),
            "code": data.get("code", ""),
            "article": data.get("article", ""),
            "product_name": data.get("product", {}).get("meta", {}).get("href", "")
        })
    except:
        pass
    
    if (i + 1) % 50 == 0:
        print(f"  {i+1}/{total} загружено...")
        time.sleep(1)

print(f"\n✓ Загружено {len(variants_data)} variant")

# Сохраняем
with open(DATA_DIR / "variants.json", "w", encoding="utf-8") as f:
    json.dump(variants_data, f, ensure_ascii=False, indent=2)
print(f"💾 Сохранено в variants.json")

# Загружаем в BigQuery
print("\n📤 Загрузка в BigQuery...")
full_table = f"{PROJECT_ID}.{DATASET_ID}.brv_variants"
job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE", autodetect=True)
job = bq_client.load_table_from_json(variants_data, full_table, job_config=job_config)
job.result()
print(f"✅ brv_variants: {len(variants_data)} записей")

print("\n" + "=" * 50)
print("✅ ГОТОВО!")
print("=" * 50)
