"""
Поиск платежа Капитал 1 = 327,500
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Find Капитал 1 payment of 327,500
q = """
SELECT 
    p.name,
    p.moment,
    SAFE_CAST(p.sum AS FLOAT64) / 100 as amount,
    e.name as expense_name,
    p.paymentPurpose,
    o.name as org
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_organization` o
    ON REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = o.id
WHERE e.name LIKE '%Капитал 1%'
    AND CAST(p.applicable AS STRING) = 'true'
ORDER BY p.moment DESC
LIMIT 20
"""
print('Последние платежи с Капитал 1:')
print('='*90)
for r in client.query(q).result():
    print(f'{r.moment} | {r.amount:>12,.0f} | {r.org}')
