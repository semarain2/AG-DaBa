# -*- coding: utf-8 -*-
"""Check assortment field format in brv_demand_positions"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 60)
print("CHECKING ASSORTMENT FORMAT")
print("=" * 60)

# 1. Check raw assortment values
print("\n1. Sample assortment values:")
q1 = """
SELECT DISTINCT assortment
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
WHERE d.moment >= '2024-01-01'
LIMIT 10
"""
for r in client.query(q1).result():
    print(f"  {r.assortment}")

# 2. Try different regex patterns
print("\n2. Testing extraction patterns:")
q2 = """
SELECT 
    assortment,
    REGEXP_EXTRACT(assortment, r'product/([^/]+)') as pattern1,
    REGEXP_EXTRACT(assortment, r'/([^/]+)$') as pattern2,
    REGEXP_EXTRACT(assortment, r'variant/([^/]+)') as variant
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
WHERE d.moment >= '2024-01-01'
LIMIT 5
"""
for r in client.query(q2).result():
    print(f"  assortment: {r.assortment}")
    print(f"    product: {r.pattern1}, last: {r.pattern2}, variant: {r.variant}")

# 3. Check if products are in brv_variant instead
print("\n3. Checking brv_variant table:")
q3 = """
SELECT 
    v.name as variant_name,
    p.name as product_name,
    p.pathName
FROM `moysklad-cloudreports.MoiSklad.brv_variant` v
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p ON v.product = p.id
WHERE p.pathName LIKE '5%'
LIMIT 10
"""
try:
    for r in client.query(q3).result():
        print(f"  {r.variant_name} -> {r.product_name}")
except Exception as e:
    print(f"  Error: {e}")

# 4. Check brv_product directly for 5 Готовая продукция
print("\n4. Products in '5 Gotovaya produkciya':")
q4 = """
SELECT name, pathName
FROM `moysklad-cloudreports.MoiSklad.brv_product`
WHERE pathName LIKE '5%'
ORDER BY name
LIMIT 15
"""
for r in client.query(q4).result():
    print(f"  {r.name[:40]} | {r.pathName[:40] if r.pathName else ''}")

print("\n" + "=" * 60)
