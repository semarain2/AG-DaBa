# -*- coding: utf-8 -*-
"""Check Linkage and Quantity in brv_productionstagecompletion"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("SCHEMA CHECK: Stage Completion Linkage")
print("="*60)

# Check main table columns for 'productionTask'
table_id = "moysklad-cloudreports.MoiSklad.brv_productionstagecompletion"
try:
    table = client.get_table(table_id)
    cols = [f.name for f in table.schema]
    print(f"Columns in {table_id}:")
    print(cols)
    
    if 'productionTask' in cols:
        print("\nSUCCESS: Found 'productionTask' column.")
    else:
        print("\nWARNING: 'productionTask' column NOT found.")

except Exception as e:
    print(f"Error: {e}")

print("\nChecking for positions/products table for quantity...")
# Check for a sub-table that might hold the quantity
sub_tables = [
    "brv_productionstagecompletion_products",
    "brv_productionstagecompletion_productionrows",
    "brv_productionstagecompletion_processingrows"
]

for t in sub_tables:
    tid = f"moysklad-cloudreports.MoiSklad.{t}"
    try:
        table = client.get_table(tid)
        print(f"\nFound table: {t}")
        print([f.name for f in table.schema])
    except:
        print(f"  Table {t} does not exist.")
