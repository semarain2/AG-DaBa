# -*- coding: utf-8 -*-
"""Get product sales through variant table for production planning"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 60)
print("PRODUCT SALES 2024-2025 (via brv_variant)")
print("=" * 60)

# Get sales through variant -> product
q = """
WITH sales_data AS (
    SELECT 
        REGEXP_EXTRACT(dp.assortment, r'variant/([^/]+)') as variant_id,
        SAFE_CAST(dp.quantity AS FLOAT64) as qty,
        SAFE_CAST(dp.price AS FLOAT64)/100 as price,
        d.moment
    FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
    JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
    WHERE d.applicable = 'true' 
        AND d.moment >= '2024-01-01'
),
variant_products AS (
    SELECT 
        v.id as variant_id,
        v.name as variant_name,
        REGEXP_EXTRACT(v.product, r'/([^/]+)$') as product_id
    FROM `moysklad-cloudreports.MoiSklad.brv_variant` v
)
SELECT 
    COALESCE(p.name, vp.variant_name, 'Unknown') as product_name,
    p.pathName as category,
    REGEXP_EXTRACT(COALESCE(p.name, vp.variant_name), r'^[0-9]+') as model_num,
    SUM(s.qty) as total_qty,
    SUM(s.qty * s.price) as total_revenue,
    COUNT(*) as transactions
FROM sales_data s
LEFT JOIN variant_products vp ON s.variant_id = vp.variant_id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p ON vp.product_id = p.id
WHERE p.pathName LIKE '5 Готовая продукция%' OR p.pathName IS NULL
GROUP BY product_name, category, model_num
ORDER BY total_revenue DESC
LIMIT 30
"""

print("\nTop products by revenue:")
print("-" * 80)
total_rev = 0
total_qty = 0
for r in client.query(q).result():
    name = r.product_name[:35] if r.product_name else 'NULL'
    cat = (r.category or '')[:25]
    model = r.model_num or '-'
    rev = r.total_revenue or 0
    qty = r.total_qty or 0
    total_rev += rev
    total_qty += qty
    print(f"  {name:35} | {model:5} | {qty:8.0f} pcs | {rev:12,.0f}")

print("-" * 80)
print(f"  {'TOTAL':35} |       | {total_qty:8.0f} pcs | {total_rev:12,.0f}")
print("\n" + "=" * 60)

# Group by model number for production plan
print("\n\nGROUPED BY MODEL NUMBER:")
print("=" * 60)
q2 = """
WITH sales_data AS (
    SELECT 
        REGEXP_EXTRACT(dp.assortment, r'variant/([^/]+)') as variant_id,
        SAFE_CAST(dp.quantity AS FLOAT64) as qty,
        SAFE_CAST(dp.price AS FLOAT64)/100 as price
    FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
    JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
    WHERE d.applicable = 'true' 
        AND d.moment >= '2024-01-01'
),
variant_products AS (
    SELECT 
        v.id as variant_id,
        v.name as variant_name,
        REGEXP_EXTRACT(v.product, r'/([^/]+)$') as product_id
    FROM `moysklad-cloudreports.MoiSklad.brv_variant` v
)
SELECT 
    REGEXP_EXTRACT(COALESCE(p.name, vp.variant_name), r'^([0-9]+)') as model,
    SUM(s.qty) as total_qty,
    SUM(s.qty * s.price) as total_revenue
FROM sales_data s
LEFT JOIN variant_products vp ON s.variant_id = vp.variant_id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p ON vp.product_id = p.id
WHERE p.pathName LIKE '5 Готовая продукция%'
GROUP BY model
HAVING model IS NOT NULL
ORDER BY total_revenue DESC
"""

print("\nModel | Qty | Revenue")
print("-" * 40)
for r in client.query(q2).result():
    model = r.model or '-'
    rev = r.total_revenue or 0
    qty = r.total_qty or 0
    print(f"  {model:6} | {qty:8.0f} | {rev:12,.0f}")

print("\n" + "=" * 60)
