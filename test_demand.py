"""Test BigQuery brv_demand format"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

q = """SELECT moment, sum, agent, organization, name 
       FROM `moysklad-cloudreports.MoiSklad.brv_demand` 
       WHERE applicable = 'true' LIMIT 5"""

print("Testing brv_demand:")
for r in client.query(q).result():
    print(f"moment={r.moment!r}")
    print(f"sum={r.sum!r}")
    print(f"org={r.organization}")
    print("---")
