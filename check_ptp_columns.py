# -*- coding: utf-8 -*-
"""
Check ALL columns in brv_productiontask_products
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("Checking brv_productiontask_products columns...")
query = """
    SELECT column_name, data_type 
    FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS` 
    WHERE table_name = 'brv_productiontask_products'
"""
try:
    results = list(client.query(query).result())
    for row in results:
        print(f"  {row.column_name}: {row.data_type}")
        
except Exception as e:
    print(f"Error: {e}")
