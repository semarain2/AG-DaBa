"""
Проверка формата данных paymentout
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

q = """
SELECT organization, expenseItem
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout`
LIMIT 3
"""

print("Формат данных paymentout:")
for r in client.query(q).result():
    print(f'organization: {r.organization[:100] if r.organization else "NULL"}...')
    print(f'expenseItem: {r.expenseItem[:100] if r.expenseItem else "NULL"}...')
    print()
