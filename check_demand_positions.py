"""Check brv_demand_positions for December/January data"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-sync-key.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check columns
q = """SELECT column_name FROM MoiSklad_Sync.INFORMATION_SCHEMA.COLUMNS 
WHERE table_name = 'brv_demand_positions'"""
print("Columns:")
cols = [r.column_name for r in client.query(q).result()]
for c in cols:
    print(f"  {c}")

# Count total
q2 = """SELECT COUNT(*) as cnt FROM MoiSklad_Sync.brv_demand_positions"""
for r in client.query(q2).result():
    print(f"\nTotal: {r.cnt} rows")

# Check by event_moment month
q3 = """
SELECT 
    FORMAT_TIMESTAMP('%Y-%m', event_moment) as month, 
    COUNT(*) as cnt 
FROM MoiSklad_Sync.brv_demand_positions 
WHERE event_moment >= '2025-11-01'
GROUP BY month ORDER BY month
"""
print("\nBy month (recent):")
for r in client.query(q3).result():
    print(f"  {r.month}: {r.cnt}")
