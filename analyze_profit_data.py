"""
Анализ данных для расчёта чистой прибыли
"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("="*60)
print("АНАЛИЗ ДАННЫХ ДЛЯ РАСЧЁТА ЧИСТОЙ ПРИБЫЛИ")
print("="*60)

# 1. Check paymentout expense categories
print("\n1. Статьи расходов в paymentout:")
q1 = """
SELECT expenseItem, COUNT(*) as cnt, SUM(SAFE_CAST(sum AS FLOAT64))/100 as total
FROM `moysklad-cloudreports.MoiSklad_Sync.brv_paymentout`
WHERE CAST(applicable AS STRING) = 'true'
GROUP BY expenseItem
"""
for r in client.query(q1).result():
    item = str(r.expenseItem)[:70] if r.expenseItem else 'NULL'
    print(f"  {item}: {r.cnt} записей, {r.total:,.0f}")

# 2. Check demand positions for cost
print("\n2. Себестоимость в demand_positions:")
try:
    q2 = """
    SELECT 
        COUNT(*) as cnt,
        SUM(SAFE_CAST(cost AS FLOAT64))/100 as total_cost,
        SUM(SAFE_CAST(price AS FLOAT64) * SAFE_CAST(quantity AS FLOAT64))/100 as total_price
    FROM `moysklad-cloudreports.MoiSklad_Sync.brv_demand_positions`
    """
    for r in client.query(q2).result():
        print(f"  Позиций: {r.cnt}")
        print(f"  Общая себестоимость: {r.total_cost:,.0f}" if r.total_cost else "  Себестоимость: НЕТ ДАННЫХ")
        print(f"  Общая цена: {r.total_price:,.0f}" if r.total_price else "  Цена: НЕТ ДАННЫХ")
except Exception as e:
    print(f"  Ошибка: {e}")

print("\n" + "="*60)
