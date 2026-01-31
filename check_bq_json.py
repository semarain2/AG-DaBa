# -*- coding: utf-8 -*-
"""
Check content of productionRows column in brv_productiontask
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import os
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("Fetching productionRows sample...")
query = """
    SELECT name, productionRows
    FROM `moysklad-cloudreports.MoiSklad.brv_productiontask`
    WHERE productionRows IS NOT NULL
    LIMIT 1
"""

try:
    results = list(client.query(query).result())
    for row in results:
        print(f"Task: {row.name}")
        print(f"productionRows raw type: {type(row.productionRows)}")
        
        try:
            # It might be a JSON string or already parsed
            data = json.loads(row.productionRows) if isinstance(row.productionRows, str) else row.productionRows
            print(json.dumps(data, indent=2, ensure_ascii=False))
        except Exception as e:
            print(f"Failed to parse JSON: {e}")
            print(f"Raw content: {row.productionRows[:500]}...")

except Exception as e:
    print(f"Error: {e}")
