"""
Проверка структуры уже загруженных данных productiontask
"""
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(project=PROJECT_ID, credentials=creds)

# Проверяем какие колонки есть в brv_productiontask_full
print("Колонки в brv_productiontask_full:")
query = f"""
SELECT column_name, data_type
FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_productiontask_full'
ORDER BY ordinal_position
"""
for row in client.query(query).result():
    print(f"  {row.column_name}: {row.data_type}")

# Проверяем есть ли products в данных
print("\nПример данных (1 запись):")
query = f"""
SELECT * 
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_full`
LIMIT 1
"""
for row in client.query(query).result():
    for key, value in row.items():
        val_str = str(value)[:100] if value else "NULL"
        print(f"  {key}: {val_str}")

# Проверяем productionRows - может там есть данные
print("\nПроверка поля productionRows (5 примеров):")
query = f"""
SELECT id, productionRows
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_full`
WHERE productionRows IS NOT NULL AND productionRows != ''
LIMIT 5
"""
for row in client.query(query).result():
    print(f"  ID: {row.id}")
    print(f"  productionRows: {str(row.productionRows)[:200]}...")
    print()
