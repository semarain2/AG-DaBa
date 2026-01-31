"""Debug customerorder products query"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check raw data from customerorder_positions for 5 Готовая продукция
print("=== Raw customerorder_positions for 5 GP (2024+) ===")
q1 = """
SELECT 
    p.name as product_name,
    p.pathName as category,
    SAFE_CAST(cop.quantity AS FLOAT64) as qty,
    SAFE_CAST(cop.price AS FLOAT64) as price,
    co.moment
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder_positions` cop
JOIN `moysklad-cloudreports.MoiSklad.brv_customerorder` co ON cop.entity_id = co.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(cop.assortment, r'product/([^/]+)') = p.id
WHERE co.applicable = 'true'
    AND co.moment >= '2024-01-01'
    AND p.pathName LIKE '5 Готовая продукция%'
LIMIT 20
"""
for r in client.query(q1).result():
    revenue = (r.qty or 0) * (r.price or 0)
    print(f"  {r.product_name[:40] if r.product_name else 'NULL'} | Rev: {revenue:,.0f} | Moment: {r.moment}")

print("\n=== Count by category (no date filter) ===")
q2 = """
SELECT 
    SPLIT(p.pathName, '/')[SAFE_OFFSET(1)] as group2,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(cop.quantity AS FLOAT64) * SAFE_CAST(cop.price AS FLOAT64)) as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder_positions` cop
JOIN `moysklad-cloudreports.MoiSklad.brv_customerorder` co ON cop.entity_id = co.id
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p 
    ON REGEXP_EXTRACT(cop.assortment, r'product/([^/]+)') = p.id
WHERE p.pathName LIKE '5 Готовая продукция%'
GROUP BY group2
ORDER BY revenue DESC
"""
for r in client.query(q2).result():
    print(f"  {r.group2} | Count: {r.cnt} | Revenue: {r.revenue:,.0f}")
