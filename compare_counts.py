import requests
import os
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

from getpass import getpass

# Config
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

ENTITIES_TO_CHECK = {
    "customerorder": "brv_customerorder",
    "demand": "brv_demand",
    "supply": "brv_supply",
    "move": "brv_move",
    "paymentin": "brv_paymentin",
    "paymentout": "brv_paymentout",
    "processing": "brv_processing",
    "productionstagecompletion": "brv_productionstagecompletion",
    "product": "brv_product",
    "counterparty": "brv_counterparty"
}

def get_moysklad_count(session, entity):
    url = f"{API_BASE}/entity/{entity}"
    try:
        response = session.get(url, params={"limit": 1})
        if response.status_code == 200:
            return response.json()["meta"]["size"]
        else:
            print(f"❌ API Error {entity}: {response.status_code}")
            return -1
    except Exception as e:
        print(f"❌ Connection Error {entity}: {e}")
        return -1

def get_bigquery_count(client, table):
    try:
        query = f"SELECT COUNT(*) as count FROM `{PROJECT_ID}.{DATASET_ID}.{table}`"
        results = list(client.query(query).result())
        return results[0].count
    except Exception as e:
        print(f"❌ BigQuery Error {table}: {e}")
        return -1

def main():
    print("Ведите токен МойСклад:")
    token = getpass("Token: ")
    if not token: return

    # Setup MoySklad
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept-Encoding": "gzip"
    })

    # Setup BigQuery
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

    print(f"\n{'ENTITY':<30} | {'MOYSKLAD':<10} | {'BIGQUERY':<10} | {'DIFF':<10}")
    print("-" * 70)

    for entity, table in ENTITIES_TO_CHECK.items():
        ms_count = get_moysklad_count(session, entity)
        bq_count = get_bigquery_count(bq_client, table)
        
        diff = ms_count - bq_count
        status = "✅" if diff == 0 else "⚠️" if abs(diff) < 10 else "❌"
        
        print(f"{entity:<30} | {ms_count:<10} | {bq_count:<10} | {status} {diff}")

if __name__ == "__main__":
    main()
