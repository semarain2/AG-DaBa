# -*- coding: utf-8 -*-
"""Check ALL revenue sources for July 2025 Daneli"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'

print("=" * 70)
print("JULY 2025 DANELI - ALL REVENUE SOURCES")
print("Target: 20,381,577.44")
print("=" * 70)

tables_with_sum = [
    'brv_customerorder',
    'brv_demand', 
    'brv_retaildemand',
    'brv_invoiceout',
    'brv_paymentin',
    'brv_cashin',
    'brv_commissionreportin',
    'brv_retailsalesreturn',
    'brv_salesreturn',
]

total = 0
for table in tables_with_sum:
    q = f"""
    SELECT 
        COUNT(*) as docs,
        SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.{table}`
    WHERE applicable = 'true' 
        AND moment >= '2025-07-01' AND moment < '2025-08-01'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    try:
        for r in client.query(q).result():
            amt = r.amount or 0
            if r.docs > 0 or amt != 0:
                sign = "+" if 'return' not in table else "-"
                print(f"\n{table}:")
                print(f"  Docs: {r.docs}, Amount: {sign}{amt:,.2f}")
                if 'return' in table:
                    total -= amt
                else:
                    total += amt
    except Exception as e:
        # Table doesn't exist or has no organization field
        pass

print("\n" + "=" * 70)
print(f"TOTAL from all sources: {total:,.2f}")
print(f"Target MoySklad: 20,381,577.44")
print(f"Difference: {20381577.44 - total:,.2f}")
print("=" * 70)

# Also check if maybe retaildemand uses store field instead of organization
print("\n\nChecking retaildemand by store:")
q2 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE applicable = 'true' 
    AND moment >= '2025-07-01' AND moment < '2025-08-01'
"""
for r in client.query(q2).result():
    print(f"  All retail: {r.docs} docs, {r.amount or 0:,.2f}")
