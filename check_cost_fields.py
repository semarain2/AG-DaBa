"""
Проверка наличия полей себестоимости в BigQuery
"""
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"

credentials = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(credentials=credentials, project=PROJECT_ID)

print("🔍 Проверка полей себестоимости в BigQuery...\n")

# Проверяем таблицы
tables_to_check = [
    "productionstagecompletion_materials",
    "productionstagecompletion_products", 
    "productionstagecompletion",
    "brv_variants",
    "variant"
]

for table in tables_to_check:
    try:
        query = f"""
        SELECT column_name, data_type
        FROM `{PROJECT_ID}.{DATASET_ID}`.INFORMATION_SCHEMA.COLUMNS
        WHERE table_name = '{table}'
        AND (
            LOWER(column_name) LIKE '%cost%' 
            OR LOWER(column_name) LIKE '%price%'
            OR LOWER(column_name) LIKE '%buy%'
            OR LOWER(column_name) LIKE '%себест%'
        )
        """
        result = client.query(query).result()
        rows = list(result)
        
        if rows:
            print(f"📦 {table}:")
            for row in rows:
                print(f"   • {row.column_name} ({row.data_type})")
        else:
            print(f"⚪ {table}: нет полей с ценой/себестоимостью")
    except Exception as e:
        print(f"❌ {table}: {e}")

print("\n✅ Готово")
