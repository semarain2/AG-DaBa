# -*- coding: utf-8 -*-
"""Clean BigQuery analysis - 2024-2025 only"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 60)
print("ANALIZ DANNYH BIGQUERY (tolko 2024-2025)")
print("=" * 60)

# 1. Revenue by month
print("\nVYRUCHKA PO MESYACAM (2024-2025):")
q1 = """
SELECT 
    EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', moment)) as year,
    EXTRACT(MONTH FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', moment)) as month,
    COUNT(*) as orders,
    SUM(SAFE_CAST(sum AS FLOAT64)) as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' 
    AND moment >= '2024-01-01'
GROUP BY year, month
ORDER BY year, month
"""
for r in client.query(q1).result():
    rev_mln = r.revenue / 1000000 if r.revenue else 0
    print(f"  {r.year}-{r.month:02d} | Orders: {r.orders} | Revenue: {rev_mln:,.1f} mln")

# 2. Revenue by organization
print("\nVYRUCHKA PO ORGANIZACIYAM (2024-2025):")
q2 = """
SELECT 
    o.name as org_name,
    COUNT(*) as orders,
    SUM(SAFE_CAST(d.sum AS FLOAT64)) as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand` d
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_organization` o 
    ON REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = o.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2024-01-01'
GROUP BY org_name
ORDER BY revenue DESC
"""
for r in client.query(q2).result():
    rev_mln = r.revenue / 1000000 if r.revenue else 0
    print(f"  {r.org_name or 'NULL'}: {r.orders} orders, {rev_mln:,.1f} mln")

# 3. Top clients 2024-2025
print("\nTOP KONTRAGENTY (2024-2025):")
q3 = """
SELECT 
    c.name as client,
    COUNT(*) as orders,
    SUM(SAFE_CAST(d.sum AS FLOAT64)) as revenue,
    MAX(d.moment) as last_order
FROM `moysklad-cloudreports.MoiSklad.brv_demand` d
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_counterparty` c 
    ON REGEXP_EXTRACT(d.agent, r'counterparty/([^/]+)') = c.id
WHERE d.applicable = 'true' 
    AND d.moment >= '2024-01-01'
GROUP BY client
ORDER BY revenue DESC
LIMIT 15
"""
for r in client.query(q3).result():
    rev_mln = r.revenue / 1000000 if r.revenue else 0
    name = r.client[:35] if r.client else 'NULL'
    last = r.last_order[:10] if r.last_order else 'N/A'
    print(f"  {name} | {r.orders} orders | {rev_mln:,.1f} mln | Last: {last}")

# 4. Products from 5 Gotovaya produkciya (2024-2025)
print("\nTOVARY '5 Gotovaya produkciya' (orders 2024-2025):")
q4 = """
SELECT 
    p.name as product,
    SPLIT(p.pathName, '/')[SAFE_OFFSET(1)] as subcategory,
    SUM(SAFE_CAST(cop.quantity AS FLOAT64)) as qty,
    SUM(SAFE_CAST(cop.quantity AS FLOAT64) * SAFE_CAST(cop.price AS FLOAT64)) as revenue,
    MAX(co.moment) as last_order
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder_positions` cop
JOIN `moysklad-cloudreports.MoiSklad.brv_customerorder` co ON cop.entity_id = co.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(cop.assortment, r'product/([^/]+)') = p.id
WHERE co.applicable = 'true' 
    AND co.moment >= '2024-01-01'
    AND p.pathName LIKE '5 Готовая продукция%'
GROUP BY product, subcategory
ORDER BY revenue DESC
LIMIT 20
"""
result = list(client.query(q4).result())
if result:
    for r in result:
        rev_mln = r.revenue / 1000000 if r.revenue else 0
        q = r.qty or 0
        name = r.product[:35] if r.product else 'NULL'
        subcat = r.subcategory or 'N/A'
        print(f"  {name} | {subcat} | {q:.0f} pcs | {rev_mln:,.1f} mln")
else:
    print("  (no products found for 2024-2025)")

print("\n" + "=" * 60)
