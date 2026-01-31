"""
Проверка себестоимости из demand_positions за октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check cost data in demand_positions
q1 = """
SELECT 
    dp.cost,
    dp.price,
    dp.quantity,
    d.name as demand_name,
    d.moment
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand` d
JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_demand_positions` dp
    ON d.id = dp.entity_id
WHERE CAST(d.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(d.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(d.moment AS TIMESTAMP)) = 10
LIMIT 10
"""

print("Примеры позиций отгрузок октябрь 2025:")
print("="*70)
for r in client.query(q1).result():
    print(f'demand: {r.demand_name}')
    print(f'  cost: {r.cost}')
    print(f'  price: {r.price}')
    print(f'  quantity: {r.quantity}')
    print()

# Total cost
q2 = """
SELECT 
    SUM(SAFE_CAST(dp.cost AS FLOAT64)) / 100 as total_cost,
    COUNT(*) as cnt
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand` d
JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_demand_positions` dp
    ON d.id = dp.entity_id
WHERE CAST(d.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(d.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(d.moment AS TIMESTAMP)) = 10
"""

print("\nИТОГО октябрь 2025:")
for r in client.query(q2).result():
    print(f'Позиций: {r.cnt}')
    print(f'Себестоимость: {r.total_cost:,.0f}' if r.total_cost else 'NULL')
