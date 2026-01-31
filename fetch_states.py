# -*- coding: utf-8 -*-
"""Fetch Production Task States"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("FETCHING STATES FOR PRODUCTION TASK")
print("="*60)

# Check if we have a table for states or can find distinct states in the task table
q = """
SELECT DISTINCT state
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
WHERE applicable = 'true'
"""

print("Distinct State IDs found:")
try:
    for r in client.query(q).result():
        print(f"  {r.state}")
except Exception as e:
    print(f"Error: {e}")

# Try to find a metadata table for states if possible, or we might valid state from context
# Usually states are in a separate metadata table or json structure. 
# Checking specifically for a table that might hold state names.
print("\nChecking for State Metadata tables:")
tables = client.list_tables('moysklad-cloudreports.MoiSklad')
for t in tables:
    if 'state' in t.table_id.lower():
        print(f"  Found table: {t.table_id}")

