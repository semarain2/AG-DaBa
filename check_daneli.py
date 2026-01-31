# -*- coding: utf-8 -*-
"""Check Daneli documents in detail"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Get Daneli org ID
q0 = """
SELECT id, name FROM `moysklad-cloudreports.MoiSklad.brv_organization`
WHERE name LIKE '%Данели%'
"""
daneli_id = None
for r in client.query(q0).result():
    print(f"Org: {r.name} -> {r.id}")
    daneli_id = r.id

print("=" * 70)
print(f"DANELI JUNE 2025 - MISSING 3.2M")
print("=" * 70)

# All demands including non-applicable
print("\n1. ALL demands (including non-applicable):")
q1 = f"""
SELECT 
    applicable,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE moment >= '2025-06-01' AND moment < '2025-07-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{daneli_id}'
GROUP BY applicable
"""
total = 0
for r in client.query(q1).result():
    rev = r.revenue or 0
    total += rev
    print(f"  applicable={r.applicable}: {r.docs} docs, {rev:,.2f}")
print(f"  TOTAL with non-applicable: {total:,.2f}")

# Retail demands for Daneli
print("\n2. Retail demands:")
q2 = f"""
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE moment >= '2025-06-01' AND moment < '2025-07-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{daneli_id}'
"""
try:
    for r in client.query(q2).result():
        rev = r.revenue or 0
        print(f"  Retail: {r.docs} docs, {rev:,.2f}")
except Exception as e:
    print(f"  Error: {e}")

# Customer orders for Daneli
print("\n3. Customer orders:")
q3 = f"""
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as order_sum
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder`
WHERE applicable = 'true'
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{daneli_id}'
"""
for r in client.query(q3).result():
    amt = r.order_sum or 0
    print(f"  Orders: {r.docs} docs, {amt:,.2f}")

# Count total Daneli demands ever synced
print("\n4. Total Daneli demands in BigQuery (all time):")
q4 = f"""
SELECT 
    EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', moment)) as year,
    COUNT(*) as docs
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{daneli_id}'
GROUP BY year
ORDER BY year
"""
for r in client.query(q4).result():
    print(f"  {r.year}: {r.docs} documents")

print("\n" + "=" * 70)
print("Missing 3.2M from Данели probably not synced to BigQuery")
print("=" * 70)
