
from google.cloud import bigquery
from google.oauth2 import service_account
import os

CREDS_FILE = 'moysklad-cloudreports-8efe83c5bf94.json'
client = bigquery.Client(project='moysklad-cloudreports', credentials=service_account.Credentials.from_service_account_file(CREDS_FILE))

print("Checking brv_productionstagecompletion columns...")
rows = client.query("SELECT * FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion` LIMIT 1").result()
for r in rows:
    print(r.keys())
