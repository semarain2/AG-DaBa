# -*- coding: utf-8 -*-
"""Analyze Production Stages and States for Model 103"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
import json

# Force UTF-8 for Windows output
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*80)
print("ANALYZING PRODUCTION STAGES (STATES) FOR MODEL 103")
print("="*80)

# 1. Distinct States in Processing documents for 103 products
# We join processing_products to filter for 103, then check the parent processing doc's state
print("\n1. distinct states for '103' production docs:")
q_states = """
SELECT 
    s.name as state_name,
    COUNT(DISTINCT pr.id) as doc_count,
    AVG(pr.processingSum) as avg_cost
FROM `moysklad-cloudreports.MoiSklad.brv_processing` pr
JOIN `moysklad-cloudreports.MoiSklad.brv_processing_products` pp ON pr.id = pp.entity_id
JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') = p.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_state` s
    ON REGEXP_EXTRACT(pr.state, r'state/([^/]+)') = s.id
WHERE p.name LIKE '%103%' AND p.name LIKE '%Полотно%'
    AND pr.moment >= '2025-01-01'
GROUP BY state_name
ORDER BY doc_count DESC
"""

for r in client.query(q_states).result():
    s_name = r.state_name or "NR (No State)"
    print(f"  State: {s_name:30} | Docs: {r.doc_count} | Avg Cost: {r.avg_cost:,.0f}")

# 2. Check if we can trace "history" of a single item? 
# MoySklad doesn't track unique items by default, but we can look at "Processing Order" -> "Processing"
# OR check if there are linked documents. 
# Let's look at one recent processing doc and its metadata.

print("\n2. Sample recent document structure:")
q_sample = """
SELECT 
    pr.name,
    pr.moment,
    pr.state,
    s.name as state_name
FROM `moysklad-cloudreports.MoiSklad.brv_processing` pr
JOIN `moysklad-cloudreports.MoiSklad.brv_processing_products` pp ON pr.id = pp.entity_id
JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') = p.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_state` s
    ON REGEXP_EXTRACT(pr.state, r'state/([^/]+)') = s.id
WHERE p.name LIKE '%103%' 
ORDER BY pr.moment DESC
LIMIT 5
"""
for r in client.query(q_sample).result():
    print(f"  Doc: {r.name} | Date: {r.moment} | State: {r.state_name}")

