# -*- coding: utf-8 -*-
"""Check product price fields in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check columns
print("=== Product table columns with 'price' or 'cost': ===")
q1 = """
SELECT column_name, data_type
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS` 
WHERE table_name = 'brv_product' 
  AND (LOWER(column_name) LIKE '%price%' OR LOWER(column_name) LIKE '%cost%')
"""
for r in client.query(q1).result():
    print(f"  {r.column_name}: {r.data_type}")

# Check sample values
print("\n=== Sample buyPrice values: ===")
q2 = """
SELECT name, buyPrice
FROM `moysklad-cloudreports.MoiSklad.brv_product` 
WHERE buyPrice IS NOT NULL AND buyPrice != ''
LIMIT 5
"""
try:
    for r in client.query(q2).result():
        print(f"  {r.name[:50]}: {r.buyPrice}")
except Exception as e:
    print(f"  Error: {e}")

print("\n=== Count products with buyPrice: ===")
q3 = """
SELECT COUNT(*) as total, COUNTIF(buyPrice IS NOT NULL AND buyPrice != '') as with_price
FROM `moysklad-cloudreports.MoiSklad.brv_product`
"""
for r in client.query(q3).result():
    print(f"  Total: {r.total}, With price: {r.with_price}")
