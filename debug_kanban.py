# -*- coding: utf-8 -*-
"""Debug Kanban Data from BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("DEBUGGING PROCESSING DATA (2025)")
print("="*60)

# 1. Check raw processing docs count
q1 = """
SELECT COUNT(*) as cnt 
FROM `moysklad-cloudreports.MoiSklad.brv_processing`
WHERE moment >= '2025-01-01' AND applicable = 'true'
"""
for r in client.query(q1).result():
    print(f"Total Active Processing Docs (2025): {r.cnt}")

# 2. Check sample processing names
print("\nSample Processing Doc Names:")
q2 = """
SELECT name, moment
FROM `moysklad-cloudreports.MoiSklad.brv_processing`
WHERE moment >= '2025-01-01' AND applicable = 'true'
ORDER BY moment DESC
LIMIT 10
"""
for r in client.query(q2).result():
    print(f"  {r.name} ({r.moment})")

# 3. Check products in processing
print("\nSample Products in Processing:")
q3 = """
SELECT 
    pr.name as doc_name,
    p.name as product_name
FROM `moysklad-cloudreports.MoiSklad.brv_processing` pr
JOIN `moysklad-cloudreports.MoiSklad.brv_processing_products` pp ON pr.id = pp.entity_id
JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') = p.id
WHERE pr.moment >= '2025-01-01' AND pr.applicable = 'true'
LIMIT 10
"""
for r in client.query(q3).result():
    print(f"  Doc: {r.doc_name[:30]}... | Prod: {r.product_name}")

# 4. Specific check for '103'
print("\nChecking specifically for '103':")
q4 = """
SELECT COUNT(*) as cnt
FROM `moysklad-cloudreports.MoiSklad.brv_product`
WHERE name LIKE '%103%'
"""
for r in client.query(q4).result():
    print(f"  Products with '103' in name: {r.cnt}")

