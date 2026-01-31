"""Debug query to check December positions join"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-sync-key.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check sample of December positions with joins
q = """
SELECT
    DATE(dp.event_moment) as sale_date,
    dp.assortment,
    p.name as product_name,
    v.name as variant_name,
    pf.pathName as folder_path,
    SAFE_CAST(dp.quantity AS FLOAT64) as qty,
    SAFE_CAST(dp.price AS FLOAT64) / 100 as price
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand_positions` dp
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_product` p 
    ON dp.assortment LIKE CONCAT('%/product/', p.id)
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_variant` v 
    ON dp.assortment LIKE CONCAT('%/variant/', v.id)
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_productfolder` pf
    ON COALESCE(p.productFolder, v.product) LIKE CONCAT('%/', pf.id)
WHERE DATE(dp.event_moment) > '2025-11-28'
LIMIT 10
"""

print("December position samples with joins:")
for r in client.query(q).result():
    print(f"  {r.sale_date}: {(r.product_name or r.variant_name or 'N/A')[:40]}")
    print(f"    folder: {r.folder_path or 'N/A'}")
    print(f"    assortment: {r.assortment[-50:] if r.assortment else 'N/A'}")
    print()

# Count how many have folder matching
q2 = """
SELECT 
    CASE 
        WHEN COALESCE(pf.pathName, '') LIKE '%Готовая продукция%' THEN 'Match'
        ELSE 'No match'
    END as status,
    COUNT(*) as cnt
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand_positions` dp
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_product` p 
    ON dp.assortment LIKE CONCAT('%/product/', p.id)
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_variant` v 
    ON dp.assortment LIKE CONCAT('%/variant/', v.id)
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_productfolder` pf
    ON COALESCE(p.productFolder, v.product) LIKE CONCAT('%/', pf.id)
WHERE DATE(dp.event_moment) > '2025-11-28'
GROUP BY status
"""

print("Folder filter matches:")
for r in client.query(q2).result():
    print(f"  {r.status}: {r.cnt}")
