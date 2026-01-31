# -*- coding: utf-8 -*-
"""P&L August 2025 Daneli - full breakdown by expense categories"""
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
print("П&У АВГУСТ 2025 - Данели Продажи")
print("=" * 70)

# === ДОХОДЫ ===
print("\n=== ДОХОДЫ ===")

# 1. Отгрузки
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
for r in client.query(q).result():
    print(f"Отгрузки (demand): {r.docs} docs, {r.amount or 0:,.2f}")
    demand = r.amount or 0

# 2. Розничные продажи
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Розница (retaildemand): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Розница: нет данных")

# 3. Комиссия
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_commissionreportin`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Комиссия (commissionreportin): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Комиссия: нет данных")

# === РАСХОДЫ ===
print("\n=== РАСХОДЫ ===")

# Возвраты покупателей
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
for r in client.query(q).result():
    print(f"Возвраты покупателей: {r.docs} docs, {r.amount or 0:,.2f}")

# Исходящие платежи
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_paymentout`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Исходящие платежи (paymentout): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Paymentout: нет данных")

# Расход (cashout)
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_cashout`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Расход наличными (cashout): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Cashout: нет данных")

# Затраты (expense)
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_expense`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Затраты (expense): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Expense: нет такой таблицы")

# Приемки (закупки)
q = f"""
SELECT COUNT(*) as docs, SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_supply`
WHERE applicable = 'true' AND moment >= '{START}' AND moment < '{END}'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        print(f"Приемки/Закупки (supply): {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("Supply: нет данных")

# === СЕБЕСТОИМОСТЬ ===
print("\n=== СЕБЕСТОИМОСТЬ ===")

# Через позиции отгрузок
q = f"""
SELECT 
    SUM(SAFE_CAST(dp.quantity AS FLOAT64) * COALESCE(SAFE_CAST(dp.cost AS FLOAT64), 0))/100 as cost
FROM `moysklad-cloudreports.MoiSklad.brv_demand_positions` dp
JOIN `moysklad-cloudreports.MoiSklad.brv_demand` d 
    ON REGEXP_EXTRACT(dp.demand, r'/([^/]+)$') = d.id
WHERE d.applicable = 'true' AND d.moment >= '{START}' AND d.moment < '{END}'
    AND REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = '{DANELI_ID}'
"""
try:
    for r in client.query(q).result():
        cost = r.cost or 0
        print(f"Себестоимость проданных товаров: {cost:,.2f}")
        print(f"Валовая прибыль: {demand - cost:,.2f}")
except Exception as e:
    print(f"Ошибка расчёта себестоимости: {e}")

print("\n" + "=" * 70)
