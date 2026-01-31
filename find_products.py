# -*- coding: utf-8 -*-
"""Find product data in BigQuery for production planning"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 60)
print("SEARCHING FOR PRODUCT DATA")
print("=" * 60)

# 1. Check brv_demand_positions (sales shipments)
print("\n1. brv_demand_positions - top products 2024-2025:")
q1 = """
SELECT 
    p.name as product,
    SPLIT(p.pathName, '/')[SAFE_OFFSET(0)] as group1,
    SUM(SAFE_CAST(dp.quantity AS FLOAT64)) as qty,
    SUM(SAFE_CAST(dp.quantity AS FLOAT64) * SAFE_CAST(dp.price AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(dp.assortment, r'product/([^/]+)') = p.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2024-01-01'
GROUP BY product, group1
ORDER BY revenue DESC
LIMIT 15
"""
for r in client.query(q1).result():
    name = r.product[:40] if r.product else 'NULL'
    rev = r.revenue or 0
    qty = r.qty or 0
    g1 = r.group1 or ''
    print(f"  {name} | {g1[:15]} | {qty:.0f} pcs | {rev:,.0f}")

# 2. Check brv_processing_products (production output)
print("\n2. brv_processing_products - what was produced 2024-2025:")
q2 = """
SELECT 
    p.name as product,
    SPLIT(p.pathName, '/')[SAFE_OFFSET(0)] as group1,
    SUM(SAFE_CAST(pp.quantity AS FLOAT64)) as qty_produced
FROM `moysklad-cloudreports.MoiSklad.brv_processing_products` pp
JOIN `moysklad-cloudreports.MoiSklad.brv_processing` pr ON pp.entity_id = pr.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') = p.id
WHERE pr.applicable = 'true'
    AND pr.moment >= '2024-01-01'
GROUP BY product, group1
ORDER BY qty_produced DESC
LIMIT 20
"""
try:
    for r in client.query(q2).result():
        name = r.product[:40] if r.product else 'NULL'
        g1 = r.group1[:15] if r.group1 else ''
        print(f"  {name} | {g1} | Produced: {r.qty_produced:.0f}")
except Exception as e:
    print(f"  Error: {e}")

# 3. Count by group1 in demand_positions
print("\n3. Sales by category (demand_positions 2024-2025):")
q3 = """
SELECT 
    SPLIT(p.pathName, '/')[SAFE_OFFSET(0)] as group1,
    COUNT(*) as lines,
    SUM(SAFE_CAST(dp.quantity AS FLOAT64)) as qty,
    SUM(SAFE_CAST(dp.quantity AS FLOAT64) * SAFE_CAST(dp.price AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(dp.assortment, r'product/([^/]+)') = p.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2024-01-01'
GROUP BY group1
ORDER BY revenue DESC
"""
for r in client.query(q3).result():
    g1 = r.group1 or 'NULL'
    print(f"  {g1[:30]} | {r.lines} lines | {r.qty:.0f} pcs | {r.revenue:,.0f}")

print("\n" + "=" * 60)
