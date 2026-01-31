"""Check brv_demand data for December and January"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-sync-key.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check what's in brv_demand name field
q = """
SELECT 
    name, 
    DATE(moment) as dt, 
    SAFE_CAST(sum AS FLOAT64)/100 as suma
FROM MoiSklad_Sync.brv_demand 
WHERE DATE(moment) > '2025-11-28'
ORDER BY moment
LIMIT 10
"""

print("Recent demand records:")
for r in client.query(q).result():
    print(f"  {r.dt}: {r.name[:80] if r.name else 'N/A'} | {r.suma:,.0f}")

# Count by month
q2 = """
SELECT 
    FORMAT_DATE('%Y-%m', DATE(moment)) as month,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(sum AS FLOAT64)/100) as total
FROM MoiSklad_Sync.brv_demand 
WHERE DATE(moment) > '2025-11-01'
GROUP BY month
ORDER BY month
"""

print("\nDemand by month:")
for r in client.query(q2).result():
    print(f"  {r.month}: {r.cnt} demands, {r.total:,.0f} total")
