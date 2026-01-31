"""
Проверка поля даты начисления в paymentout
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check columns
q = """
SELECT column_name, data_type 
FROM `moysklad-cloudreports.MoiSklad_Sync.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_paymentout'
ORDER BY ordinal_position
"""

print("Поля paymentout:")
for r in client.query(q).result():
    # Look for date-related fields
    if 'date' in r.column_name.lower() or 'moment' in r.column_name.lower() or 'incoming' in r.column_name.lower():
        print(f'>>> {r.column_name}: {r.data_type}')
    else:
        print(f'    {r.column_name}: {r.data_type}')

# Check one record
print("\n\nПример записи:")
q2 = """
SELECT name, moment, incomingDate, incomingNumber, sum
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout`
WHERE incomingDate IS NOT NULL
LIMIT 3
"""
try:
    for r in client.query(q2).result():
        print(f'name: {r.name}')
        print(f'moment: {r.moment}')
        print(f'incomingDate: {r.incomingDate}')
        print()
except Exception as e:
    print(f'Ошибка: {e}')
