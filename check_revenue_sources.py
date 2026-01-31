# -*- coding: utf-8 -*-
"""Check ALL revenue sources in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 70)
print("ALL REVENUE SOURCES 2024-01-01 to 2025-12-31")
print("=" * 70)

# 1. brv_demand (отгрузки оптовые)
q1 = """
SELECT 
    'brv_demand (отгрузки)' as source,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01' AND moment < '2026-01-01'
"""
for r in client.query(q1).result():
    print(f"\n{r.source}:")
    print(f"  Docs: {r.docs:,}")
    print(f"  Revenue: {r.revenue:,.0f}")

# 2. brv_retaildemand (розничные продажи)
q2 = """
SELECT 
    'brv_retaildemand (розница)' as source,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01' AND moment < '2026-01-01'
"""
try:
    for r in client.query(q2).result():
        print(f"\n{r.source}:")
        print(f"  Docs: {r.docs:,}")
        print(f"  Revenue: {r.revenue:,.0f}")
except Exception as e:
    print(f"\nbrv_retaildemand: Error - {e}")

# 3. brv_salesreturn (возвраты - минус)
q3 = """
SELECT 
    'brv_salesreturn (возвраты)' as source,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as returns
FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01' AND moment < '2026-01-01'
"""
try:
    for r in client.query(q3).result():
        print(f"\n{r.source}:")
        print(f"  Docs: {r.docs:,}")
        print(f"  Returns: {r.returns:,.0f}")
except Exception as e:
    print(f"\nbrv_salesreturn: Error - {e}")

# 4. brv_customerorder (заказы покупателей - для сравнения)
q4 = """
SELECT 
    'brv_customerorder (заказы)' as source,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as order_sum
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01' AND moment < '2026-01-01'
"""
try:
    for r in client.query(q4).result():
        print(f"\n{r.source}:")
        print(f"  Docs: {r.docs:,}")
        print(f"  Order Sum: {r.order_sum:,.0f}")
except Exception as e:
    print(f"\nbrv_customerorder: Error - {e}")

# 5. Check date range in data
print("\n" + "-" * 70)
print("DATE RANGE CHECK:")
q5 = """
SELECT 
    MIN(moment) as min_date,
    MAX(moment) as max_date
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true'
"""
for r in client.query(q5).result():
    print(f"  brv_demand: {r.min_date} to {r.max_date}")

print("\n" + "=" * 70)
print("SUMMARY:")
print("If retail or other sources exist, they need to be added to total revenue")
print("=" * 70)
