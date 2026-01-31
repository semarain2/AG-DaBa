"""
Детальная проверка операционных расходов октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*70)
print("ОКТЯБРЬ 2025 - ОПЕРАЦИОННЫЕ РАСХОДЫ")
print("="*70)

# Paymentout
q1 = """
SELECT 
    'paymentout' as source,
    COALESCE(e.name, 'БЕЗ СТАТЬИ') as expense_name,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(p.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(p.rate, '$.value') AS FLOAT64), 1.0)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(p.expenseItem, r'expenseitem/([^/]+)') = e.id
WHERE CAST(p.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 10
    AND COALESCE(e.name, '') NOT IN ('Перемещение', 'Закупка товаров', 'Налоги и сборы', 'Возврат')
GROUP BY expense_name
ORDER BY total DESC
"""

print("\n--- PAYMENTOUT (опер расходы) ---")
paymentout_total = 0
for r in client.query(q1).result():
    print(f'{r.expense_name:35} | {r.cnt:>4} | {r.total:>12,.0f}')
    paymentout_total += r.total or 0
print(f'{"ИТОГО PAYMENTOUT":35} |      | {paymentout_total:>12,.0f}')

# Cashout
q2 = """
SELECT 
    'cashout' as source,
    COALESCE(e.name, 'БЕЗ СТАТЬИ') as expense_name,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(c.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(c.rate, '$.value') AS FLOAT64), 1.0)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
LEFT JOIN `moysklad-cloudreports.MoiSklad_Sync.brv_expenseitem` e
    ON REGEXP_EXTRACT(c.expenseItem, r'expenseitem/([a-f0-9-]+)') = e.id
WHERE CAST(c.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 10
    AND COALESCE(e.name, '') NOT IN ('Перемещение', 'Закупка товаров', 'Налоги и сборы', 'Возврат')
GROUP BY expense_name
ORDER BY total DESC
"""

print("\n--- CASHOUT (опер расходы) ---")
cashout_total = 0
for r in client.query(q2).result():
    print(f'{r.expense_name:35} | {r.cnt:>4} | {r.total:>12,.0f}')
    cashout_total += r.total or 0
print(f'{"ИТОГО CASHOUT":35} |      | {cashout_total:>12,.0f}')

print("\n" + "="*70)
print(f'ВСЕГО ОПЕР РАСХОДЫ: {paymentout_total + cashout_total:,.0f}')
print(f'МойСклад ожидает: 4,552,353')
print(f'Разница: {4552353 - (paymentout_total + cashout_total):,.0f}')
print("="*70)

# Check БЕЗ СТАТЬИ items that are excluded
print("\n--- ЗАПИСИ БЕЗ СТАТЬИ (исключены, но может нужно включить?) ---")
q3 = """
SELECT 
    'paymentout' as source,
    COUNT(*) as cnt,
    SUM(SAFE_CAST(p.sum AS FLOAT64)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout` p
WHERE CAST(p.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(p.moment AS TIMESTAMP)) = 10
    AND (p.expenseItem IS NULL OR p.expenseItem = '')
"""
for r in client.query(q3).result():
    print(f'Paymentout без статьи: {r.cnt} записей, сумма: {r.total:,.0f}')

q4 = """
SELECT 
    COUNT(*) as cnt,
    SUM(SAFE_CAST(c.sum AS FLOAT64)) / 100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_cashout` c
WHERE CAST(c.applicable AS STRING) = 'true'
    AND EXTRACT(YEAR FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 2025
    AND EXTRACT(MONTH FROM SAFE_CAST(c.moment AS TIMESTAMP)) = 10
    AND (c.expenseItem IS NULL OR c.expenseItem = '')
"""
for r in client.query(q4).result():
    print(f'Cashout без статьи: {r.cnt} записей, сумма: {r.total:,.0f}')
