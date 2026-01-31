"""
Проверка полей себестоимости в demand
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check demand fields
q = """
SELECT column_name, data_type 
FROM `moysklad-cloudreports.MoiSklad_Sync.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_demand'
ORDER BY ordinal_position
"""

print("Поля таблицы brv_demand:")
print("="*50)
for r in client.query(q).result():
    print(f'{r.column_name}: {r.data_type}')

# Check if there's overhead field
print("\n\nПроверка поля overhead в demand:")
q2 = """
SELECT name, overhead, sum
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand`
WHERE overhead IS NOT NULL
LIMIT 3
"""
for r in client.query(q2).result():
    print(f'name: {r.name}')
    print(f'overhead: {r.overhead}')
    print(f'sum: {r.sum}')
    print()
