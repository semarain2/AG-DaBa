"""
Проверка поля expenseItem в cashout
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Проверяем запись 327,500
q = """
SELECT *
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout`
WHERE SAFE_CAST(sum AS FLOAT64) / 100 = 327500
LIMIT 1
"""
print('Запись 327,500:')
for r in client.query(q).result():
    for key in ['name', 'expenseItem', 'description', 'paymentPurpose']:
        val = getattr(r, key, None) if hasattr(r, key) else None
        print(f'  {key}: {val}')
