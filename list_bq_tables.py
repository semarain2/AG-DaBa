from google.cloud import bigquery
from google.oauth2 import service_account

# Setup connection
creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

dataset_id = "moysklad-cloudreports.MoiSklad_Sync"

print(f"Listing tables in {dataset_id}...")

tables = client.list_tables(dataset_id)
table_names = [table.table_id for table in tables]

# Keywords to look for
keywords = [
    "process", "prod", "task", "stage", "tech", "map", "order", "status", "labor", "pay", "cost"
]

print("\n--- Potential Matches ---")
found_tables = []
for name in table_names:
    print(name) # Print all to see full list first
    if any(k in name.lower() for k in keywords):
        found_tables.append(name)

print("\n--- Investigation List ---")
for t in found_tables:
    print(f"Checking schema for: {t}")
    table_ref = client.dataset("MoiSklad_Sync").table(t)
    table = client.get_table(table_ref)
    print(f"  Fields: {[f.name for f in table.schema]}")
