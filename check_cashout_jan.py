"""
Проверка cashout за январь 2026
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check cashout for January 2026
q = """
SELECT 
    c.name,
    c.moment,
    SAFE_CAST(c.sum AS FLOAT64) / 100 as amount,
    e.name as expense_name
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(c.expenseItem, r'expenseitem/([^/]+)') = e.id
WHERE CAST(c.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2026
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 1
ORDER BY amount DESC
"""

print('CASHOUT за январь 2026:')
print('='*70)
total = 0
for r in client.query(q).result():
    print(f'{r.moment} | {r.amount:>12,.0f} | {r.expense_name}')
    total += r.amount or 0
print('='*70)
print(f'ИТОГО: {total:,.0f}')
