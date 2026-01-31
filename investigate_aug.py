# -*- coding: utf-8 -*-
"""Deep investigation: why BigQuery differs from MoySklad P&L"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'

print("=" * 70)
print("DEEP INVESTIGATION: AUGUST 2025 Данели Продажи")
print("MoySklad target: 15,685,229.00")
print("=" * 70)

# Check demand (shipments) - this is usually what P&L uses
print("\n1. brv_demand (отгрузки):")
q1 = f"""
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as total
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2025-08-01' AND moment < '2025-09-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
for r in client.query(q1).result():
    print(f"  Docs: {r.docs}, Total: {r.total:,.2f}")
    demand_total = r.total

# Check demand_positions for detailed revenue
print("\n2. brv_demand_positions (детально по позициям):")
q2 = f"""
SELECT 
    SUM(SAFE_CAST(dp.quantity AS FLOAT64) * SAFE_CAST(dp.price AS FLOAT64))/100 as revenue,
    SUM(SAFE_CAST(dp.quantity AS FLOAT64) * SAFE_CAST(dp.price AS FLOAT64) - 
        SAFE_CAST(dp.quantity AS FLOAT64) * COALESCE(SAFE_CAST(dp.cost AS FLOAT64), 0))/100 as profit
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d 
    ON dp.demand = d.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2025-08-01' AND d.moment < '2025-09-01'
    AND REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
for r in client.query(q2).result():
    print(f"  Revenue from positions: {r.revenue:,.2f}")
    print(f"  Profit from positions: {r.profit:,.2f}")

# Check if there are discounts applied
print("\n3. Checking for discounts in demand:")
q3 = f"""
SELECT 
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as total_sum,
    SUM(SAFE_CAST(COALESCE(vatSum, '0') AS FLOAT64))/100 as vat_sum
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2025-08-01' AND moment < '2025-09-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q3).result():
        print(f"  Total sum: {r.total_sum:,.2f}")
        print(f"  VAT sum: {r.vat_sum:,.2f}")
        print(f"  Without VAT: {(r.total_sum or 0) - (r.vat_sum or 0):,.2f}")
except:
    print("  VAT field not available")

# Compare with target
print("\n" + "=" * 70)
print(f"DEMAND total: {demand_total:,.2f}")
print(f"MoySklad P&L: 15,685,229.00")
print(f"Difference: {15685229 - demand_total:,.2f}")
print("=" * 70)

# Maybe P&L includes salesreturn separately
print("\n4. Checking salesreturn for August:")
q4 = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as total
FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn`
WHERE applicable = 'true' 
    AND moment >= '2025-08-01' AND moment < '2025-09-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
for r in client.query(q4).result():
    print(f"  Returns: {r.docs} docs, {r.total or 0:,.2f}")
    net = demand_total - (r.total or 0)
    print(f"  Demand - Returns = {net:,.2f}")
