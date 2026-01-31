"""
Прямая синхронизация всех статей расходов
"""
import requests
import getpass
from google.cloud import bigquery
from google.oauth2 import service_account
from datetime import datetime
import json

# Get token
token = getpass.getpass("MoySklad API Token: ")

# Fetch all expense items from API
print("Загружаем статьи расходов из МойСклад...")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

response = requests.get(
    "https://api.moysklad.ru/api/remap/1.2/entity/expenseitem",
    headers=headers,
    params={"limit": 1000}
)
response.raise_for_status()
data = response.json()
items = data.get("rows", [])

print(f"Получено {len(items)} статей расходов:")
for item in items:
    print(f"  - {item.get('name')}")

# Transform for BigQuery
transformed = []
for item in items:
    row = {
        "entity_id": item.get("id", ""),
        "event_moment": datetime.utcnow().isoformat(),
        "id": item.get("id", ""),
        "name": item.get("name", ""),
        "description": item.get("description", ""),
        "code": item.get("code", ""),
        "externalCode": item.get("externalCode", ""),
        "meta": json.dumps(item.get("meta", {})) if item.get("meta") else ""
    }
    transformed.append(row)

# Load to BigQuery
print("\nЗагрузка в BigQuery...")
creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

table_id = "moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem"

job_config = bigquery.LoadJobConfig(
    write_disposition="WRITE_TRUNCATE",
    autodetect=True
)

job = client.load_table_from_json(transformed, table_id, job_config=job_config)
job.result()

print(f"✅ Загружено {len(transformed)} статей расходов в brv_expenseitem")
