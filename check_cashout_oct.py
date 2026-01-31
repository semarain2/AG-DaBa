"""
Проверка cashout за октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# All cashout for October 2025
q = """
SELECT 
    c.name,
    c.moment,
    SAFE_CAST(c.sum AS FLOAT64) / 100 as amount,
    c.expenseItem,
    c.description
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
WHERE CAST(c.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 10
ORDER BY amount DESC
"""

print("CASHOUT за октябрь 2025:")
print("="*70)
total = 0
for r in client.query(q).result():
    expense = r.expenseItem[:50] if r.expenseItem else 'НЕТ СТАТЬИ'
    print(f'{r.name} | {r.amount:>12,.0f} | {expense}')
    total += r.amount or 0
print("="*70)
print(f'ИТОГО: {total:,.0f}')
