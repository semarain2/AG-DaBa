# -*- coding: utf-8 -*-
"""Check Schema of linked task tables"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("SCHEMA CHECK: LINKED TABLES")
print("="*60)

def check_table(table_name):
    table_id = f"moysklad-cloudreports.MoiSklad.{table_name}"
    try:
        table = client.get_table(table_id)
        print(f"\nTable: {table_name}")
        for field in table.schema:
            print(f"  {field.name} ({field.field_type})")
    except Exception as e:
        print(f"\nTable {table_name} not found or error: {e}")

check_table("brv_productiontask_products")
check_table("brv_productiontask_productionrows")
