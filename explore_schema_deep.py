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
        
        print("1. Searching for LINK columns in 'brv_productionstagecompletion'...")
        q1 = """
        SELECT column_name, data_type 
        FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
        WHERE table_name = 'brv_productionstagecompletion'
          AND (LOWER(column_name) LIKE '%task%' 
               OR LOWER(column_name) LIKE '%row%' 
               OR LOWER(column_name) LIKE '%order%'
               OR LOWER(column_name) LIKE '%link%'
               OR LOWER(column_name) LIKE '%parent%')
        """
        results1 = list(client.query(q1).result())
        if results1:
            for r in results1:
                print(f" - Found candidate: {r.column_name} ({r.data_type})")
        else:
            print(" - No obvious link columns found.")

        print("\n2. Checking 'brv_productionrow' structure (Maybe completions are here?)...")
        q2 = """
        SELECT column_name, data_type 
        FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
        WHERE table_name = 'brv_productionrow'
        """
        for r in client.query(q2).result():
            print(f" - {r.column_name}")

        print("\n3. Sample check of 'brv_productionrow' data...")
        q3 = """
        SELECT *
        FROM `moysklad-cloudreports.MoiSklad.brv_productionrow`
        LIMIT 1
        """
        for r in client.query(q3).result():
            print(dict(r))
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
