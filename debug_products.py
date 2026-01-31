from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

def debug_join():
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    client = bigquery.Client(project=PROJECT_ID, credentials=creds)

    # Check 1: See raw assortment URL and extracted ID
    query = f"""
    SELECT 
        dp.assortment as raw_url,
        REGEXP_EXTRACT(dp.assortment, r'([0-9a-f]{{{8}}}-[0-9a-f]{{{4}}}-[0-9a-f]{{{4}}}-[0-9a-f]{{{4}}}-[0-9a-f]{{{12}}})$') as extracted_id
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` dp
    LIMIT 3
    """
    print("--- RAW URL vs EXTRACTED ID ---")
    try:
        rows = list(client.query(query).result())
        for row in rows:
            print(f"RAW: {row.raw_url}")
            print(f"EXTRACTED: {row.extracted_id}")
            print("-" * 20)
    except Exception as e:
        print(e)
        
    # Check 2: Check for specific missing ID
    target_id = "30ace2f2-e53a-11eb-0a80-08fd00160ab7"
    query2 = f"SELECT id, name, meta FROM `{PROJECT_ID}.{DATASET_ID}.brv_assortment` WHERE id = '{target_id}'"
    print(f"\n--- LOOKING FOR {target_id} ---")
    try:
        rows = list(client.query(query2).result())
        if not rows:
            print("❌ NOT FOUND in brv_assortment")
        for row in rows:
            print(f"✅ FOUND! Name: {row.name}")
            print(f"Meta: {row.meta}")
    except Exception as e:
        print(e)

if __name__ == "__main__":
    debug_join()
