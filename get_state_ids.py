"""Extract unique state IDs from BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json

creds = service_account.Credentials.from_service_account_file(
    'moysklad-cloudreports-8efe83c5bf94.json'
)
client = bigquery.Client(credentials=creds, project='moysklad-cloudreports')

query = """
SELECT DISTINCT 
    JSON_EXTRACT_SCALAR(state, '$.meta.href') as href
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask` 
WHERE state IS NOT NULL 
LIMIT 50
"""

print("Уникальные ID статусов:")
for row in client.query(query).result():
    if row.href:
        state_id = row.href.split('/')[-1]
        print(f"  {state_id}")
