# -*- coding: utf-8 -*-
"""Debug Kanban Data v2 - Checking Production Tasks"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("DEBUGGING DATA SOURCES v2")
print("="*60)

# 1. Check Processing without date filter
print("\n1. Checking brv_processing (ANY date):")
q1 = """
SELECT COUNT(*) as cnt, MAX(moment) as last_date
FROM `moysklad-cloudreports.MoiSklad.brv_processing`
where applicable = 'true'
"""
try:
    for r in client.query(q1).result():
        print(f"  Total Docs: {r.cnt}")
        print(f"  Last Date: {r.last_date}")
except Exception as e:
    print(f"  Error: {e}")

# 2. Check Production Task (brv_productiontask)
print("\n2. Checking brv_productiontask:")
q2 = """
SELECT COUNT(*) as cnt, MAX(moment) as last_date
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
WHERE applicable = 'true'
"""
try:
    for r in client.query(q2).result():
        print(f"  Total TASKS: {r.cnt}")
        print(f"  Last Date: {r.last_date}")
except Exception as e:
    print(f"  Error (maybe table doesn't exist?): {e}")

# 3. Check Production Stage Completions
print("\n3. Checking brv_productionstagecompletion:")
q3 = """
SELECT COUNT(*) as cnt, MAX(moment) as last_date 
FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion`
WHERE applicable = 'true'
"""
try:
    for r in client.query(q3).result():
        print(f"  Total Stage Completions: {r.cnt}")
        print(f"  Last Date: {r.last_date}")
except Exception as e:
    print(f"  Error: {e}")

