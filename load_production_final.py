"""
Проверка и загрузка скачанных production данных в BigQuery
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

print("=" * 60)
print("📂 СКАЧАННЫЕ ФАЙЛЫ:")
print("=" * 60)

files_mapping = {
    "productiontask.json": "brv_productiontask_2m",
    "productiontask_products.json": "brv_productiontask_products_2m",
    "productiontask_productionrows.json": "brv_productiontask_productionrows_2m",
    "productionstagecompletion.json": "brv_productionstagecompletion_2m",
    "productionstagecompletion_materials.json": "brv_productionstagecompletion_materials_2m",
    "productionstagecompletion_products.json": "brv_productionstagecompletion_products_2m",
}

found = {}
for filename, table in files_mapping.items():
    filepath = DATA_DIR / filename
    if filepath.exists():
        data = json.load(open(filepath, encoding="utf-8"))
        size_mb = filepath.stat().st_size / 1024 / 1024
        print(f"  ✅ {filename}: {len(data)} записей ({size_mb:.1f} MB)")
        found[filename] = (data, table)
    else:
        print(f"  ❌ {filename}: не найден")

print(f"\n📊 ИТОГО: {len(found)} файлов\n")

# Загрузка в BigQuery
if found:
    print("=" * 60)
    print("📤 ЗАГРУЗКА В BIGQUERY:")
    print("=" * 60)
    
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)
    
    def transform(row):
        result = {"event_moment": datetime.now(timezone.utc).isoformat()}
        for k, v in row.items():
            if k == "meta": continue
            if isinstance(v, dict):
                result[k] = v.get("meta", {}).get("href", json.dumps(v, ensure_ascii=False))
            elif isinstance(v, (list, bool)):
                result[k] = json.dumps(v, ensure_ascii=False)
            elif v is not None:
                result[k] = str(v)
            else:
                result[k] = ""
        return result
    
    for filename, (data, table_name) in found.items():
        print(f"\n  {table_name}...", end=" ", flush=True)
        try:
            transformed = [transform(row) for row in data]
            full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
            
            job_config = bigquery.LoadJobConfig(
                write_disposition="WRITE_TRUNCATE",
                autodetect=True
            )
            job = bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
            job.result()
            print(f"✅ {len(transformed)} записей")
        except Exception as e:
            print(f"❌ {e}")

print("\n" + "=" * 60)
print("✅ ГОТОВО!")
print("=" * 60)
