# -*- coding: utf-8 -*-
"""Find Link Column in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("SEARCHING FOR LINK COLUMN")
print("="*60)

# Search for any column with 'productionTask' or 'Task' in name
q = """
SELECT table_name, column_name
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE column_name LIKE '%productionTask%' 
   OR column_name LIKE '%target%'
   OR column_name LIKE '%parent%'
"""

try:
    results = client.query(q).result()
    print("Found potential link columns:")
    for r in results:
        print(f"  Table: {r.table_name} | Col: {r.column_name}")
except Exception as e:
    print(f"Error: {e}")
    
print("\nChecking keys in brv_productionstagecompletion again:")
# Just in case I missed it or casing
q2 = """
SELECT *
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_productionstagecompletion'
"""
for r in client.query(q2).result():
    print(f"  {r.column_name}")
