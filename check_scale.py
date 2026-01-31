# -*- coding: utf-8 -*-
"""Check actual values in brv_demand vs real data"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 60)
print("CHECKING DATA SCALE - 2024-2025")
print("=" * 60)

# User says: 432 million for 2 years (2024-01-01 to 2025-12-15)
# We got: 37 billion

# Check total sum
print("\n1. Total from brv_demand (raw):")
q1 = """
SELECT 
    SUM(SAFE_CAST(sum AS FLOAT64)) as total_raw
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01'
    AND moment <= '2025-12-15'
"""
for r in client.query(q1).result():
    raw = r.total_raw or 0
    print(f"  Raw value: {raw:,.0f}")
    print(f"  Divided by 100: {raw/100:,.0f}")
    print(f"  Divided by 1000: {raw/1000:,.0f}")
    print(f"  User says: 432,187,857.67")
    print(f"  Ratio: {raw / 432187857.67:.2f}")

# Check a sample order
print("\n2. Sample orders to check value format:")
q2 = """
SELECT 
    name, moment, sum
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01'
ORDER BY moment DESC
LIMIT 5
"""
for r in client.query(q2).result():
    print(f"  {r.name} | {r.moment} | sum={r.sum}")

# Check if there's organization filter issue
print("\n3. Check by organization:")
q3 = """
SELECT 
    REGEXP_EXTRACT(organization, r'organization/([^/]+)') as org_id,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(sum AS FLOAT64)) as total
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01'
GROUP BY org_id
"""
for r in client.query(q3).result():
    print(f"  {r.org_id} | {r.cnt} orders | {r.total:,.0f}")

print("\n" + "=" * 60)
