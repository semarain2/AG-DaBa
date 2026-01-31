# -*- coding: utf-8 -*-
"""Fetch Production Stages from BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("FETCHING PRODUCTION STAGES (brv_productionstage)")
print("="*60)

q_stages = """
SELECT 
    id, 
    name, 
    description
FROM `moysklad-cloudreports.MoiSklad.brv_productionstage`
WHERE applicable = 'true'
ORDER BY name
"""

try:
    print(f"{'ID':<36} | {'Name'}")
    print("-" * 60)
    for r in client.query(q_stages).result():
        print(f"{r.id:<36} | {r.name}")

except Exception as e:
    print(f"Error querying brv_productionstage: {e}")
    # Fallback: check processing stages from the completion table if stage table missing
    print("\nFallback: checking stages from brv_productionstagecompletion...")
    q_fallback = """
    SELECT DISTINCT 
        REGEXP_EXTRACT(productionStage, r'productionstage/([^/]+)') as stage_id
    FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion`
    LIMIT 20
    """
    for r in client.query(q_fallback).result():
        print(f"Stage ID found in completions: {r.stage_id}")

