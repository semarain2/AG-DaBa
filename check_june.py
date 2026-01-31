# -*- coding: utf-8 -*-
"""Check June 2025 specifically"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 70)
print("JUNE 2025 REVENUE CHECK")
print("User's MoySklad: 16,639,285.98")
print("=" * 70)

# Check brv_demand June 2025
q1 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64)) as raw_sum,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as divided_100
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
"""
print("\nbrv_demand (June 2025):")
for r in client.query(q1).result():
    print(f"  Documents: {r.docs}")
    print(f"  Raw sum: {r.raw_sum:,.0f}")
    print(f"  Divided by 100: {r.divided_100:,.2f}")

# Check brv_retaildemand June 2025
q2 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE applicable = 'true' 
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
"""
print("\nbrv_retaildemand (June 2025):")
try:
    for r in client.query(q2).result():
        print(f"  Documents: {r.docs}")
        print(f"  Revenue: {r.revenue:,.2f}")
except Exception as e:
    print(f"  Error: {e}")

# Check all organizations
q3 = """
SELECT 
    o.name as org,
    COUNT(*) as docs,
    SUM(SAFE_CAST(d.sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand` d
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_organization` o 
    ON REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = o.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2025-06-01' AND d.moment < '2025-07-01'
GROUP BY org
"""
print("\nBy organization (June 2025):")
total = 0
for r in client.query(q3).result():
    rev = r.revenue or 0
    total += rev
    print(f"  {r.org}: {r.docs} docs, {rev:,.2f}")
print(f"  TOTAL: {total:,.2f}")

# Add retail if exists
print("\n" + "=" * 70)
print(f"Target: 16,639,285.98")
print(f"BigQuery brv_demand: {total:,.2f}")
print(f"Difference: {16639285.98 - total:,.2f}")
print("=" * 70)
