# -*- coding: utf-8 -*-
"""Product trend analysis - quarter by quarter"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 70)
print("PRODUCT TREND ANALYSIS BY QUARTER")
print("=" * 70)

# Get sales by product and quarter
q = """
WITH sales_data AS (
    SELECT 
        REGEXP_EXTRACT(dp.assortment, r'variant/([^/]+)') as variant_id,
        SAFE_CAST(dp.quantity AS FLOAT64) as qty,
        d.moment,
        CONCAT(EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)), 
               '-Q', EXTRACT(QUARTER FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment))) as quarter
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
    COALESCE(p.name, vp.variant_name) as product_name,
    s.quarter,
    SUM(s.qty) as qty
FROM sales_data s
LEFT JOIN variant_products vp ON s.variant_id = vp.variant_id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p ON vp.product_id = p.id
WHERE p.pathName LIKE '5 Готовая продукция%'
    AND COALESCE(p.name, vp.variant_name) LIKE 'Полотно%'
GROUP BY product_name, quarter
ORDER BY product_name, quarter
"""

# Organize data by product
products = {}
quarters = set()
for r in client.query(q).result():
    name = r.product_name
    if name not in products:
        products[name] = {}
    products[name][r.quarter] = r.qty
    quarters.add(r.quarter)

quarters = sorted(quarters)

# Calculate totals and trends for top products
print("\nTOP PRODUCTS WITH QUARTERLY BREAKDOWN:")
print("-" * 70)
print(f"{'Product':<25} |", end="")
for q in quarters:
    print(f" {q:>8} |", end="")
print(" Trend")
print("-" * 70)

# Get top products by total
product_totals = [(name, sum(data.values())) for name, data in products.items()]
product_totals.sort(key=lambda x: x[1], reverse=True)

# Show top 15 products with trends
for name, total in product_totals[:15]:
    data = products[name]
    short_name = name[:25]
    print(f"{short_name:<25} |", end="")
    
    values = []
    for q in quarters:
        val = data.get(q, 0)
        values.append(val)
        print(f" {val:>8.0f} |", end="")
    
    # Calculate trend (compare last 2 quarters to first 2)
    if len(values) >= 4:
        recent = sum(values[-2:])
        earlier = sum(values[:2])
        if earlier > 0:
            change = ((recent - earlier) / earlier) * 100
            if change > 20:
                trend = "UP"
            elif change < -20:
                trend = "DOWN"
            else:
                trend = "STABLE"
            print(f" {trend} ({change:+.0f}%)")
        else:
            print(" NEW")
    else:
        print(" -")

# Summary: what to produce for January 2025 (Q1)
print("\n" + "=" * 70)
print("JANUARY 2025 FORECAST (based on Q4-2025 trend)")
print("=" * 70)

# Get Q4-2025 and Q3-2025 data to project January
q2 = """
WITH sales_data AS (
    SELECT 
        REGEXP_EXTRACT(dp.assortment, r'variant/([^/]+)') as variant_id,
        SAFE_CAST(dp.quantity AS FLOAT64) as qty,
        EXTRACT(MONTH FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as month,
        EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as year
    FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
    JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d ON dp.entity_id = d.id
    WHERE d.applicable = 'true' 
        AND d.moment >= '2025-01-01'
),
variant_products AS (
    SELECT 
        v.id as variant_id,
        v.name as variant_name,
        REGEXP_EXTRACT(v.product, r'/([^/]+)$') as product_id
    FROM `moysklad-cloudreports.MoiSklad.brv_variant` v
)
SELECT 
    COALESCE(p.name, vp.variant_name) as product_name,
    SUM(CASE WHEN month BETWEEN 10 AND 11 THEN qty ELSE 0 END) as q4_qty,
    SUM(CASE WHEN month = 1 THEN qty ELSE 0 END) as jan_qty
FROM sales_data s
LEFT JOIN variant_products vp ON s.variant_id = vp.variant_id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p ON vp.product_id = p.id
WHERE p.pathName LIKE '5 Готовая продукция%'
    AND COALESCE(p.name, vp.variant_name) LIKE 'Полотно%'
GROUP BY product_name
ORDER BY q4_qty DESC
LIMIT 15
"""

print(f"\n{'Product':<30} | Oct-Nov 2025 | Jan 2025 | Jan-26 Forecast")
print("-" * 70)

for r in client.query(q2).result():
    name = r.product_name[:30] if r.product_name else 'NULL'
    q4 = r.q4_qty or 0
    jan = r.jan_qty or 0
    # January is typically 40% of Q4 monthly rate (seasonal drop)
    forecast = (q4 / 2) * 0.5  # Half of Q4 monthly average
    print(f"{name:<30} | {q4:>12.0f} | {jan:>8.0f} | {forecast:>14.0f}")

print("\n" + "=" * 70)
