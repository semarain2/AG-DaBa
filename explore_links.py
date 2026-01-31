# -*- coding: utf-8 -*-
"""Explore potential links in Completion tables"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("DEEP DIVE: Table Discovery & Content Inspection")
print("="*60)

# 1. List ALL tables
print("\n--- ALL TABLES ---")
tables = client.list_tables('moysklad-cloudreports.MoiSklad')
found_tables = []
for t in tables:
    if "production" in t.table_id.lower():
        found_tables.append(t.table_id)
        print(t.table_id)

# 2. Inspect Stage Completion Content (looking for task link)
print("\n--- SAMPLE COMPLETION RECORD (Full) ---")
q = """
SELECT * 
FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion`
WHERE attributes IS NOT NULL
LIMIT 1
"""
for r in client.query(q).result():
    # Convert Row to dict
    d = dict(r)
    # Print nicely
    print(json.dumps(d, indent=2,  default=str, ensure_ascii=False))

# 3. Inspect Completion Products
print("\n--- SAMPLE COMPLETION PRODUCT ---")
q2 = """
SELECT * 
FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products`
LIMIT 1
"""
for r in client.query(q2).result():
    print(dict(r))
