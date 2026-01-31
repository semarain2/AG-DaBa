from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

def inspect_schema():
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    client = bigquery.Client(project=PROJECT_ID, credentials=creds)

    query = f"SELECT assortment FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` LIMIT 1"
    
    print("QUERY:", query)
    try:
        rows = list(client.query(query).result())
        for row in rows:
            print(f"Assortment ({type(row.assortment)}): {row.assortment}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_schema()
