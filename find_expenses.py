# -*- coding: utf-8 -*-
"""Find expense categories in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'
START = '2025-08-01'
END = '2025-09-01'

print("=" * 70)
print("ПОИСК СТАТЕЙ РАСХОДОВ - АВГУСТ 2025 ДАНЕЛИ")
print("=" * 70)

# Check expenseitem table
print("\n1. Таблица brv_expenseitem (справочник статей расходов):")
q = """
SELECT id, name FROM `moysklad-cloudreports.MoiSklad.brv_expenseitem`
LIMIT 30
"""
try:
    for r in client.query(q).result():
        print(f"  {r.name}")
except Exception as e:
    print(f"  Ошибка: {e}")

# Check paymentout with expenseitem
print("\n2. brv_paymentout с привязкой к статье:")
q = f"""
SELECT 
    ei.name as expense_item,
    COUNT(*) as docs,
    SUM(SAFE_CAST(p.sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_paymentout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_expenseitem` ei
    ON REGEXP_EXTRACT(p.expenseItem, r'/([^/]+)$') = ei.id
WHERE p.applicable = 'true' AND p.moment >= '{START}' AND p.moment < '{END}'
    AND REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = '{DANELI_ID}'
GROUP BY expense_item
ORDER BY amount DESC
"""
try:
    total = 0
    for r in client.query(q).result():
        name = r.expense_item or 'Без статьи'
        print(f"  {name}: {r.amount or 0:,.2f}")
        total += r.amount or 0
    print(f"  ИТОГО: {total:,.2f}")
except Exception as e:
    print(f"  Ошибка: {e}")

# Check cashout with expenseitem
print("\n3. brv_cashout с привязкой к статье:")
q = f"""
SELECT 
    ei.name as expense_item,
    COUNT(*) as docs,
    SUM(SAFE_CAST(p.sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_cashout` p
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_expenseitem` ei
    ON REGEXP_EXTRACT(p.expenseItem, r'/([^/]+)$') = ei.id
WHERE p.applicable = 'true' AND p.moment >= '{START}' AND p.moment < '{END}'
    AND REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = '{DANELI_ID}'
GROUP BY expense_item
ORDER BY amount DESC
"""
try:
    total = 0
    for r in client.query(q).result():
        name = r.expense_item or 'Без статьи'
        print(f"  {name}: {r.amount or 0:,.2f}")
        total += r.amount or 0
    print(f"  ИТОГО: {total:,.2f}")
except Exception as e:
    print(f"  Ошибка: {e}")

print("\n" + "=" * 70)
