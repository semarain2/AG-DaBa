"""
Проверка таблиц с себестоимостью
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check for positions tables
q = """
SELECT table_name 
FROM `moysklad-cloudreports.MoiSklad_Sync.INFORMATION_SCHEMA.TABLES`
WHERE table_name LIKE '%position%' OR table_name LIKE '%cost%'
ORDER BY table_name
"""

print("Таблицы с позициями/себестоимостью:")
print("="*50)
for r in client.query(q).result():
    print(f'  {r.table_name}')

# Check brv_demand_positions if exists
print("\nПроверка brv_demand_positions:")
try:
    q2 = """
    SELECT column_name, data_type 
    FROM `moysklad-cloudreports.MoiSklad_Sync.INFORMATION_SCHEMA.COLUMNS`
    WHERE table_name = 'brv_demand_positions'
    ORDER BY ordinal_position
    """
    for r in client.query(q2).result():
        print(f'  {r.column_name}: {r.data_type}')
except Exception as e:
    print(f'  Ошибка: {e}')
