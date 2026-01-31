"""
Проверка expenses запроса
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

q = """
SELECT
    FORMAT_TIMESTAMP('%Y-%m', SAFE_CAST(p.moment AS TIMESTAMP)) as month,
    o.name as org_name,
    e.name as expense_name,
    SUM(SAFE_CAST(p.sum AS FLOAT64)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_organization` o 
    ON REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = o.id
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e 
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
WHERE CAST(p.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 10
GROUP BY month, org_name, expense_name
ORDER BY total DESC
LIMIT 15
"""

print("Paymentout октябрь 2025 - группировка по орг+статья:")
for r in client.query(q).result():
    print(f'{r.month} | {r.org_name or "NULL":15} | {r.expense_name or "NULL":20} | {r.total:>12,.0f}')
