# -*- coding: utf-8 -*-
"""Debug Links v2: Find connection between Task and Completion"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("SEARCHING FOR LINK: Task <-> Completion")
print("="*60)

# 1. SQL Search for Link Table
print("\n1. Searching for Link Tables...")
tables = client.list_tables('moysklad-cloudreports.MoiSklad')
for t in tables:
    if 'link' in t.table_id.lower() or 'relation' in t.table_id.lower():
        print(f"  Found potential link table: {t.table_id}")

# 2. Inspect Completion Record Attributes (often keys are hidden here)
print("\n2. Inspecting Completion Attributes & Columns...")
q = """
SELECT *
FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion`
WHERE attributes IS NOT NULL
LIMIT 1
"""
try:
    for r in client.query(q).result():
        # Print all columns to be sure
        print("  Columns found:", r.keys())
        # Print attributes content
        if r.attributes:
            print("  Attributes JSON:", r.attributes)
except Exception as e:
    print(f"Error reading completion: {e}")

# 3. Check for specific 'productionTask' id pattern in ANY column of Completion
# We'll take a known Task ID (if we had one) or just look for patterns
# But simplest is to check if any column *looks* like a parent link
# e.g. checking 'externalCode' or 'name' just in case? Unlikely.

# 4. Check if we can find a join via products?
# Does completion_products have a link to task?
print("\n3. Inspecting Completion Products schema...")
try:
    table = client.get_table("moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products")
    print("  Cols:", [f.name for f in table.schema])
except Exception as e:
    print(f"  Error: {e}")
