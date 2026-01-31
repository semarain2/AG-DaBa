# -*- coding: utf-8 -*-
"""Check Schema of brv_productionstagecompletion"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("SCHEMA CHECK: brv_productionstagecompletion")
print("="*60)

table_id = "moysklad-cloudreports.MoiSklad.brv_productionstagecompletion"
try:
    table = client.get_table(table_id)
    print(f"Table columns: {len(table.schema)}")
    for schema_field in table.schema:
        print(f"  {schema_field.name} ({schema_field.field_type})")

    print("\nSample Data (first 3 rows):")
    q = f"SELECT * FROM `{table_id}` LIMIT 3"
    for r in client.query(q).result():
        print(dict(r))
except Exception as e:
    print(f"Error: {e}")
