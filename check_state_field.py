"""Check state field format in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json

creds = service_account.Credentials.from_service_account_file(
    'moysklad-cloudreports-8efe83c5bf94.json'
)
client = bigquery.Client(credentials=creds, project='moysklad-cloudreports')

# Check state field format
query = """
SELECT DISTINCT state 
FROM `moysklad-cloudreports.MoiSklad.brv_productiontask` 
WHERE state IS NOT NULL 
LIMIT 10
"""

print("State field examples:")
for row in client.query(query).result():
    print(f"Raw: {repr(row.state)[:200]}")
    try:
        parsed = json.loads(row.state) if isinstance(row.state, str) else row.state
        if isinstance(parsed, dict):
            print(f"  Parsed name: {parsed.get('name', 'NO NAME')}")
    except:
        print(f"  Not JSON, raw value: {row.state[:100]}")
    print()
