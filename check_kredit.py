"""
Детальная проверка Проценты по кредиту за октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Find all "Проценты по кредиту" payments
q = """
SELECT 
    'paymentout' as source,
    p.name,
    p.moment,
    SAFE_CAST(p.sum AS FLOAT64) / 100 as amount,
    o.name as org
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_organization` o
    ON REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = o.id
WHERE CAST(p.applicable AS STRING) = 'true'
    AND e.name = 'Проценты по кредиту'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 10
ORDER BY p.moment
"""

print("ПРОЦЕНТЫ ПО КРЕДИТУ октябрь 2025:")
print("="*80)
total = 0
for r in client.query(q).result():
    print(f'{r.moment} | {r.org:20} | {r.amount:>12,.0f}')
    total += r.amount or 0
print("="*80)
print(f'ИТОГО: {total:,.0f}')
print(f'МойСклад: 1,642,250')
print(f'Разница: {1642250 - total:,.0f}')

# Check cashout for same
print("\n\nCASHOUT Проценты по кредиту октябрь 2025:")
q2 = """
SELECT 
    c.name,
    c.moment,
    SAFE_CAST(c.sum AS FLOAT64) / 100 as amount
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(c.expenseItem, r'expenseitem/([a-f0-9-]+)') = e.id
WHERE CAST(c.applicable AS STRING) = 'true'
    AND e.name = 'Проценты по кредиту'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 10
ORDER BY c.moment
"""
cashout_total = 0
for r in client.query(q2).result():
    print(f'{r.moment} | {r.amount:>12,.0f}')
    cashout_total += r.amount or 0
print(f'ИТОГО CASHOUT: {cashout_total:,.0f}')
