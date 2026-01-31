"""
Детальная проверка расходов за октябрь 2025
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*70)
print("ОКТЯБРЬ 2025 - РАСХОДЫ (paymentout + cashout)")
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
GROUP BY expense_name
ORDER BY total DESC
"""

print("\n--- PAYMENTOUT ---")
paymentout_total = 0
for r in client.query(q1).result():
    print(f'{r.expense_name:35} | {r.cnt:>4} | {r.total:>15,.0f}')
    paymentout_total += r.total or 0
print(f'{"ИТОГО PAYMENTOUT":35} |      | {paymentout_total:>15,.0f}')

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
GROUP BY expense_name
ORDER BY total DESC
"""

print("\n--- CASHOUT ---")
cashout_total = 0
for r in client.query(q2).result():
    print(f'{r.expense_name:35} | {r.cnt:>4} | {r.total:>15,.0f}')
    cashout_total += r.total or 0
print(f'{"ИТОГО CASHOUT":35} |      | {cashout_total:>15,.0f}')

print("\n" + "="*70)
print(f'ВСЕГО (paymentout + cashout): {paymentout_total + cashout_total:,.0f}')
print("="*70)

# Подсчет по категориям
print("\n--- ПО КАТЕГОРИЯМ ---")
print(f'Себестоимость (Закупка товаров) - нужно посмотреть в МойСклад')
print(f'Операционные расходы - все кроме Перемещение, Закупка, Возврат, Налоги')
