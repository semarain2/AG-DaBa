"""Debug href matching issue"""
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

creds = service_account.Credentials.from_service_account_file('moysklad-sync-key.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=== rpt_prodazhi.ssylka_na_tovar (sample) ===")
q1 = "SELECT ssylka_na_tovar FROM MoiSklad_Sync.rpt_prodazhi LIMIT 3"
for r in client.query(q1).result():
    print(f"  {r.ssylka_na_tovar[:100]}")

print("\n=== brv_assortment.href (sample) ===")
q2 = "SELECT href FROM MoiSklad_Sync.brv_assortment WHERE type='variant' LIMIT 3"
for r in client.query(q2).result():
    print(f"  {r.href[:100]}")
