"""
Проверка расходов за январь 2026
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check January 2026 expenses by category
q = """
SELECT 
    COALESCE(e.name, 'БЕЗ СТАТЬИ') as expense_name,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(p.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(p.rate, '$.value') AS FLOAT64), 1.0)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
WHERE CAST(p.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2026
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 1
GROUP BY expense_name
ORDER BY total DESC
"""

print('ЯНВАРЬ 2026 - РАСХОДЫ ПО СТАТЬЯМ:')
print('='*70)
print(f'{"Статья":35} | {"Кол-во":>6} | {"Сумма":>15}')
print('-'*70)

total = 0
for r in client.query(q).result():
    print(f'{r.expense_name:35} | {r.cnt:>6} | {r.total:>15,.0f}')
    total += r.total or 0

print('='*70)
print(f'{"ИТОГО":35} |        | {total:>15,.0f}')
