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
        
        # 1. Check completion_products
        print("checking brv_productionstagecompletion_products...")
        q1 = """
        SELECT column_name
        FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
        WHERE table_name = 'brv_productionstagecompletion_products'
        """
        cols = [r.column_name for r in client.query(q1).result()]
        print(f"Columns: {cols}")
        
        print("\nSample Data:")
        q2 = "SELECT * FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products` LIMIT 3"
        for r in client.query(q2).result():
            print(dict(r))

        # 2. Check if brv_productiontask has anything
        print("\nchecking brv_productiontask columns...")
        q3 = """
        SELECT column_name
        FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
        WHERE table_name = 'brv_productiontask'
        """
        cols_task = [r.column_name for r in client.query(q3).result()]
        print(f"Columns: {cols_task}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
