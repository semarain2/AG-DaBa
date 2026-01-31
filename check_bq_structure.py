# -*- coding: utf-8 -*-
"""
Check BigQuery table structure for cost/price fields
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

tables_to_check = ['brv_productiontask_products', 'brv_productionrow']

print("Checking tables for 'cost', 'price', 'sum' fields...")

for table in tables_to_check:
    print(f"\n--- Checking table: {table} ---")
    query = f"""
        SELECT column_name, data_type 
        FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS` 
        WHERE table_name = '{table}'
    """
    try:
        results = list(client.query(query).result())
        if not results:
            print("  Table not found or access denied.")
            continue
            
        found_interesting = False
        for row in results:
            col = row.column_name.lower()
            if any(x in col for x in ['cost', 'price', 'sum', 'amount', 'value']):
                print(f"  FOUND: {row.column_name} ({row.data_type})")
                found_interesting = True
        
        if not found_interesting:
            print("  No obvious cost/price fields found.")
            # Выведем первые 5 любых полей для примера понимания структуры
            print("  Some columns:", [r.column_name for r in results[:5]])
            
    except Exception as e:
        print(f"  Error: {e}")
