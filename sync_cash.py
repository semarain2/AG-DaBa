"""
Полная синхронизация cashout и cashin
"""
import requests
import getpass
from google.cloud import bigquery
from google.oauth2 import service_account
from datetime import datetime
import json
import time

# Get token
token = getpass.getpass("MoySklad API Token: ")

headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

def sync_entity(entity_name, table_name):
    print(f"\n{'='*50}")
    print(f"📦 {entity_name}")
    print(f"{'='*50}")
    
    all_rows = []
    offset = 0
    limit = 1000
    
    while True:
        print(f"  Загрузка offset={offset}...")
        response = requests.get(
            f"https://api.moysklad.ru/api/remap/1.2/entity/{entity_name}",
            headers=headers,
            params={"limit": limit, "offset": offset}
        )
        response.raise_for_status()
        data = response.json()
        rows = data.get("rows", [])
        
        if not rows:
            break
        
        all_rows.extend(rows)
        print(f"    Получено {len(all_rows)} записей...")
        
        if len(rows) < limit:
            break
        
        offset += limit
        time.sleep(0.1)
    
    if not all_rows:
        print("  Нет данных")
        return
    
    # Transform for BigQuery
    transformed = []
    for item in all_rows:
        row = {"entity_id": item.get("id", ""), "event_moment": datetime.utcnow().isoformat()}
        for k, v in item.items():
            if isinstance(v, (dict, list)):
                row[k] = json.dumps(v, ensure_ascii=False)
            elif v is not None:
                row[k] = str(v)
            else:
                row[k] = ""
        transformed.append(row)
    
    # Load to BigQuery (full replace)
    table_id = f"moysklad-cloudreports.MoiSklad_Sync.{table_name}"
    
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE",
        autodetect=True
    )
    
    job = client.load_table_from_json(transformed, table_id, job_config=job_config)
    job.result()
    
    print(f"  ✅ Загружено {len(transformed)} записей в {table_name}")

# Sync both
sync_entity("cashout", "brv_cashout")
sync_entity("cashin", "brv_cashin")

print("\n✅ ГОТОВО!")
