"""
Разбивка cashout по статьям за октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Cashout breakdown for October 2025
q = """
SELECT 
    COALESCE(e.name, 'БЕЗ СТАТЬИ') as expense_name,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(c.sum AS FLOAT64)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(c.expenseItem, r'expenseitem/([a-f0-9-]+)') = e.id
WHERE CAST(c.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 10
GROUP BY expense_name
ORDER BY total DESC
"""

print("CASHOUT октябрь 2025 по статьям:")
print("="*60)
total_opex = 0
total_excluded = 0
for r in client.query(q).result():
    excluded = r.expense_name in ('Перемещение', 'Закупка товаров', 'Налоги и сборы', 'Возврат', 'БЕЗ СТАТЬИ')
    marker = '❌' if excluded else '✅'
    print(f'{marker} {r.expense_name:35} | {r.cnt:>3} | {r.total:>12,.0f}')
    if excluded:
        total_excluded += r.total or 0
    else:
        total_opex += r.total or 0
print("="*60)
print(f'✅ ОПЕР РАСХОДЫ: {total_opex:,.0f}')
print(f'❌ ИСКЛЮЧЕНО: {total_excluded:,.0f}')
