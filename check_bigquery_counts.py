from google.cloud import bigquery
from google.oauth2 import service_account
import os
from pathlib import Path

# Config
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"

def check_counts():
    try:
        creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
        client = bigquery.Client(project=PROJECT_ID, credentials=creds)
        
        print(f"Fetching tables from {PROJECT_ID}.{DATASET_ID}...")
        
        # 1. Get all tables
        tables_query = f"""
            SELECT table_name 
            FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.TABLES` 
            WHERE table_type = 'BASE TABLE'
            ORDER BY table_name
        """
        tables_job = client.query(tables_query)
        tables = [row.table_name for row in tables_job.result()]
        
        print(f"Found {len(tables)} tables.")
        print("-" * 75)
        print(f"{'Table Name':<50} | {'Row Count':<15}")
        print("-" * 75)
        
        # 2. Count each
        for table in tables:
            try:
                # Use faster Approximate Count if possible, or exact count
                # For exact count:
                query = f"SELECT COUNT(*) as count FROM `{PROJECT_ID}.{DATASET_ID}.{table}`"
                query_job = client.query(query)
                results = list(query_job.result())
                count = results[0].count
                print(f"{table:<50} | {count:<15}")
            except Exception as e:
                print(f"{table:<50} | ❌ Error: {e}")

    except Exception as e:
        print(f"Failed to connect to BigQuery: {e}")

if __name__ == "__main__":
    check_counts()
