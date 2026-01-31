# -*- coding: utf-8 -*-
"""Find State ID of a known Completed Task"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("FINDING STATE ID FOR '8225 шлиф 2301'")
print("="*60)

# Search for the task by approximate name
q = """
SELECT id, name, momentum, state, updated
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
WHERE name LIKE '%8225%шлиф%2301%'
LIMIT 5
"""

# Note: Field might be 'moment' not 'momentum', checking schema...
# Schema in Step 191 says 'moment'.

q = """
SELECT id, name, moment, state, updated
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
WHERE name LIKE '%8225%2301%' -- Broader search to be safe
LIMIT 5
"""

try:
    results = list(client.query(q).result())
    if not results:
        print("No exact match found. Searching for any '8225'...")
        q2 = """
        SELECT id, name, moment, state, updated
        FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
        WHERE name LIKE '%8225%'
        ORDER BY moment DESC
        LIMIT 5
        """
        results = list(client.query(q2).result())

    for r in results:
        print(f"\nTask: {r.name}")
        print(f"  ID: {r.id}")
        print(f"  Time: {r.moment}")
        print(f"  State ID: {r.state}")
        
except Exception as e:
    print(f"Error: {e}")
