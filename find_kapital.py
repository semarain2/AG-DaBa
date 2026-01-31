"""
Поиск Капитал 1 в январе 2026
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check if Капитал 1 exists in expenseitem
q1 = """
SELECT id, name FROM `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem`
WHERE name LIKE '%Капитал%'
"""
print('Статьи с "Капитал":')
for r in client.query(q1).result():
    print(f'  {r.id}: {r.name}')

# Check all paymentout for January 2026 (including those without expense item)
q2 = """
SELECT 
    p.name,
    p.description,
    p.paymentPurpose,
    SAFE_CAST(p.sum AS FLOAT64) / 100 as amount,
    p.moment,
    p.expenseItem,
    e.name as expense_name
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
WHERE CAST(p.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2026
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 1
ORDER BY amount DESC
"""
print('\nВСЕ платежи января 2026:')
print('='*80)
for r in client.query(q2).result():
    exp = r.expense_name or 'БЕЗ СТАТЬИ'
    purpose = str(r.paymentPurpose)[:40] if r.paymentPurpose else ''
    print(f'{r.amount:>12,.0f} | {exp:20} | {purpose}')
