# -*- coding: utf-8 -*-
"""Find missing 3.2M in June 2025"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 70)
print("FINDING MISSING 3.2M - JUNE 2025")
print("=" * 70)

# 1. Check non-applicable demands
print("\n1. NON-APPLICABLE demands (maybe should count?):")
q1 = """
SELECT 
    applicable,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE moment >= '2025-06-01' AND moment < '2025-07-01'
GROUP BY applicable
"""
for r in client.query(q1).result():
    rev = r.revenue or 0
    print(f"  applicable={r.applicable}: {r.docs} docs, {rev:,.2f}")

# 2. Check invoiceout (счета-фактуры)
print("\n2. brv_invoiceout (invoices):")
q2 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_invoiceout`
WHERE applicable = 'true' 
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
"""
try:
    for r in client.query(q2).result():
        rev = r.revenue or 0
        print(f"  Documents: {r.docs}, Revenue: {rev:,.2f}")
except Exception as e:
    print(f"  Table not found or error: {e}")

# 3. Check paymentin (incoming payments)
print("\n3. brv_paymentin (payments received):")
q3 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_paymentin`
WHERE applicable = 'true' 
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
"""
try:
    for r in client.query(q3).result():
        amt = r.amount or 0
        print(f"  Documents: {r.docs}, Amount: {amt:,.2f}")
except Exception as e:
    print(f"  Error: {e}")

# 4. List all tables with 'sum' field that might be revenue
print("\n4. Checking other potential revenue tables...")
tables_to_check = [
    'brv_commissionreportin',
    'brv_supply',
    'brv_cashin',
]
for table in tables_to_check:
    q = f"""
    SELECT 
        COUNT(*) as docs,
        SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.{table}`
    WHERE applicable = 'true' 
        AND moment >= '2025-06-01' AND moment < '2025-07-01'
    """
    try:
        for r in client.query(q).result():
            amt = r.amount or 0
            if r.docs > 0:
                print(f"  {table}: {r.docs} docs, {amt:,.2f}")
    except:
        pass

# 5. Maybe report uses customerorder instead of demand?
print("\n5. brv_customerorder (orders, not shipments):")
q5 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as order_sum
FROM `moysklad-cloudreports.MoiSklad.brv_customerorder`
WHERE applicable = 'true' 
    AND moment >= '2025-06-01' AND moment < '2025-07-01'
"""
for r in client.query(q5).result():
    amt = r.order_sum or 0
    print(f"  Documents: {r.docs}, Order Sum: {amt:,.2f}")

print("\n" + "=" * 70)
print("NOTE: MoySklad 'Прибыли и убытки' might include different doc types")
print("=" * 70)
