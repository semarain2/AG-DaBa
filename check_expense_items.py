"""
Проверка статей расходов - поиск недостающих
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check unique expense items in paymentout
q1 = """
SELECT 
    DISTINCT REGEXP_EXTRACT(expenseItem, r'expenseitem/([a-f0-9-]+)') as exp_id
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout`
WHERE expenseItem IS NOT NULL
"""
paymentout_ids = set(r.exp_id for r in client.query(q1).result() if r.exp_id)
print(f'Уникальных статей в paymentout: {len(paymentout_ids)}')

# Check brv_expenseitem
q2 = 'SELECT id, name FROM `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem`'
expenseitem_data = {r.id: r.name for r in client.query(q2).result()}
print(f'Статей в brv_expenseitem: {len(expenseitem_data)}')

# Find missing ones
missing = paymentout_ids - set(expenseitem_data.keys())
print(f'\nОтсутствуют в brv_expenseitem: {len(missing)}')
if missing:
    print('Недостающие ID:')
    for m in missing:
        print(f'  {m}')

# Check what's in brv_expenseitem
print('\nСтатьи в brv_expenseitem:')
for name in sorted(expenseitem_data.values()):
    print(f'  - {name}')
