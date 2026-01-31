# -*- coding: utf-8 -*-
"""Fetch Metadata (Stores and States)"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("METADATA LOOKUP")
print("="*60)

# 1. Stores
print("\n--- STORES (Find 'GP' / 'Finished') ---")
q_store = """
SELECT id, name
FROM `moysklad-cloudreports.MoiSklad.brv_store`
"""
try:
    for r in client.query(q_store).result():
        print(f"Store: {r.name} | ID: {r.id}")
except Exception as e:
    print(f"Error fetching stores: {e}")

# 2. States (Production Task) - Try to link if possible, or just list distinct
# In BQ we might not have a direct state name table joined easily, 
# but let's check processing folder or task folder specifically if available.
# Often state is a string "entity/..." or UUID.
print("\n--- DISTINCT STATES IN TASKS ---")
q_states = """
SELECT state, COUNT(*) as cnt
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
GROUP BY state
"""
try:
    for r in client.query(q_states).result():
        print(f"State ID: {r.state} (Count: {r.cnt})")
except Exception as e:
    print(f"Error fetching states: {e}")
