from google.cloud import bigquery
from google.oauth2 import service_account
import os

# Config
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

def main():
    try:
        creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
        client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)
        
        print("Fetching all tables in dataset 'MoiSklad'...")
        tables = client.list_tables('moysklad-cloudreports.MoiSklad') 
        
        table_names = []
        for table in tables:
            table_names.append(table.table_id)
            
        print(f"Found {len(table_names)} tables:")
        # Sort and filter for relevant ones
        for t in sorted(table_names):
            if 'production' in t or 'stage' in t or 'processing' in t:
                print(f" - {t}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
