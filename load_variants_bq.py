"""
Загрузка variants.json в BigQuery
"""
import json
import time
from pathlib import Path
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data")

print("📤 Загрузка variants.json в BigQuery...")

# Читаем данные
with open(DATA_DIR / "variants.json", "r", encoding="utf-8") as f:
    variants_data = json.load(f)

print(f"  Найдено {len(variants_data)} записей")

# BigQuery
creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

full_table = f"{PROJECT_ID}.{DATASET_ID}.brv_variants"

for attempt in range(3):
    try:
        print(f"  Попытка {attempt + 1}...")
        job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_TRUNCATE", 
            autodetect=True
        )
        job = bq_client.load_table_from_json(variants_data, full_table, job_config=job_config)
        job.result()
        print(f"\n✅ brv_variants: {len(variants_data)} записей загружено!")
        break
    except Exception as e:
        print(f"  ⚠ Ошибка: {e}")
        if attempt < 2:
            print("  Пауза 10 сек...")
            time.sleep(10)
        else:
            print("  ❌ Не удалось загрузить после 3 попыток")
