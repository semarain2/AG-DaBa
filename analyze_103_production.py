# -*- coding: utf-8 -*-
"""Analyze Model 103 production lifecycle in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys

# Force UTF-8 for Windows output
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*80)
print("ANALYZING MODEL 103 PRODUCTION DATA")
print("="*80)

# 1. Find the Product ID/Name for "103" models
print("\n1. Finding '103' products...")
q_prod = """
SELECT id, name, pathName 
FROM `moysklad-cloudreports.MoiSklad.brv_product`
WHERE name LIKE '%103%' AND name LIKE '%Полотно%'
LIMIT 10
"""
products = []
for r in client.query(q_prod).result():
    print(f"  {r.id}: {r.name}")
    products.append(r.id)

# 2. Look for Processing documents (Teh.karty / Production orders) involving these products
# We look at brv_processing (header) and brv_processing_products (output) or brv_processing_materials (input)
print("\n2. Checking Production (Processing) Records for these products...")

if products:
    ids_str = ", ".join([f"'{pid}'" for pid in products])
    
    q_proc = f"""
    SELECT 
        pr.name as doc_name,
        pr.moment,
        pr.processingSum,
        pp.quantity,
        p.name as product_name,
        pr.id as doc_id,
        pr.applicable
    FROM `moysklad-cloudreports.MoiSklad.brv_processing_products` pp
    JOIN `moysklad-cloudreports.MoiSklad.brv_processing` pr ON pp.entity_id = pr.id
    JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
        ON REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') = p.id
    WHERE p.id IN ({ids_str})
    ORDER BY pr.moment DESC
    LIMIT 20
    """
    
    print("  Recent production outputs:")
    for r in client.query(q_proc).result():
        print(f"  {r.moment} | {r.doc_name} | {r.product_name[:30]} | Qty: {r.quantity}")

    # 3. Try to deduce "Stages"
    # Are there multiple processing docs linked? Or does the input material name give a hint?
    # e.g. Input: "Milled 103", Output: "Painted 103"
    print("\n3. Analyzing Materials (Inputs) for one of these productions to find previous stages...")
    
    # Take the most recent doc_id from above loop or generic check
    q_trace = f"""
    SELECT 
        mat.quantity,
        prod.name as material_name,
        prod.pathName as material_path
    FROM `moysklad-cloudreports.MoiSklad.brv_processing_materials` mat
    JOIN `moysklad-cloudreports.MoiSklad.brv_processing` pr ON mat.entity_id = pr.id
    LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` prod
        ON REGEXP_EXTRACT(mat.assortment, r'product/([^/]+)') = prod.id
    WHERE pr.id IN (
        SELECT entity_id 
        FROM `moysklad-cloudreports.MoiSklad.brv_processing_products` pp
        WHERE REGEXP_EXTRACT(pp.assortment, r'product/([^/]+)') IN ({ids_str})
        LIMIT 5
    )
    LIMIT 20
    """
    
    print("  Materials used in recent 103 production:")
    for r in client.query(q_trace).result():
        print(f"    input: {r.material_name} (Path: {r.material_path})")

else:
    print("  No '103' products found.")

