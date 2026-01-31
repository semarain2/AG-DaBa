"""
Проверка скачанных данных и загрузка в BigQuery
"""
import json
from pathlib import Path
from datetime import datetime, timezone
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data")

# Проверяем файлы
print("=" * 50)
print("📂 Файлы в production_data:")
print("=" * 50)

files_to_load = {
    "productiontask.json": "brv_productiontask_2m",
    "productiontask_products.json": "brv_productiontask_products_2m",
    "productiontask_productionrows.json": "brv_productiontask_productionrows_2m",
    "productiontask_materials.json": "brv_productiontask_materials_2m",
    "productionstagecompletion.json": "brv_productionstagecompletion_2m",
    "productionstagecompletion_materials.json": "brv_productionstagecompletion_materials_2m",
    "productionstagecompletion_products.json": "brv_productionstagecompletion_products_2m",
}

found_files = {}
for filename, table in files_to_load.items():
    filepath = DATA_DIR / filename
    if filepath.exists():
        data = json.load(open(filepath, encoding="utf-8"))
        print(f"  ✅ {filename}: {len(data)} записей ({filepath.stat().st_size / 1024 / 1024:.1f} MB)")
        found_files[filename] = (data, table)
    else:
        print(f"  ❌ {filename}: не найден")

if not found_files:
    print("\nНет файлов для загрузки!")
    exit()

# Загрузка в BigQuery
print("\n" + "=" * 50)
print("📤 Загрузка в BigQuery:")
print("=" * 50)

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def transform(row):
    result = {"event_moment": datetime.now(timezone.utc).isoformat()}
    for k, v in row.items():
        if k == "meta":
            continue
        if isinstance(v, dict):
            result[k] = v.get("meta", {}).get("href", json.dumps(v, ensure_ascii=False))
        elif isinstance(v, (list, bool)):
            result[k] = json.dumps(v, ensure_ascii=False)
        elif v is not None:
            result[k] = str(v)
        else:
            result[k] = ""
    return result

for filename, (data, table_name) in found_files.items():
    print(f"\n  {table_name}...")
    try:
        transformed = [transform(row) for row in data]
        full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
        
        job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_TRUNCATE",
            autodetect=True
        )
        job = bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
        job.result()
        print(f"  ✅ {table_name}: {len(transformed)} записей загружено")
    except Exception as e:
        print(f"  ❌ Ошибка: {e}")

print("\n" + "=" * 50)
print("✅ Готово!")
print("=" * 50)
