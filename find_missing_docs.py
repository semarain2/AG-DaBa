# -*- coding: utf-8 -*-
"""Find missing 2-3M per month"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'

print("=" * 70)
print("FINDING MISSING ~2-3M - August 2025 Данели")
print("=" * 70)

# List all tables with sales-related documents
tables = [
    'brv_demand',
    'brv_retaildemand', 
    'brv_customerorder',
    'brv_invoiceout',
    'brv_paymentout',
    'brv_paymentin',
    'brv_prepayment',
    'brv_prepaymentreturn',
    'brv_commissionreportin',
    'brv_commissionreportout',
    'brv_facturein',
    'brv_factureout',
]

for table in tables:
    q = f"""
    SELECT 
        COUNT(*) as docs,
        SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.{table}`
    WHERE applicable = 'true' 
        AND moment >= '2025-08-01' AND moment < '2025-09-01'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    try:
        for r in client.query(q).result():
            if r.docs > 0:
                print(f"{table}: {r.docs} docs, {r.amount or 0:,.2f}")
    except:
        pass

# Check if retaildemand exists without organization filter
print("\n" + "-" * 50)
print("Checking retaildemand without org filter (Aug 2025):")
q2 = """
SELECT 
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
WHERE applicable = 'true' 
    AND moment >= '2025-08-01' AND moment < '2025-09-01'
"""
try:
    for r in client.query(q2).result():
        print(f"  Total retail: {r.docs} docs, {r.amount or 0:,.2f}")
except:
    print("  No retaildemand table")

# Check count in MoySklad - how many demands should there be?
print("\n" + "-" * 50)
print("Checking total demand documents count for August:")
q3 = f"""
SELECT 
    applicable,
    COUNT(*) as docs,
    SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
FROM `moysklad-cloudreports.MoiSklad.brv_demand`
WHERE moment >= '2025-08-01' AND moment < '2025-09-01'
    AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
GROUP BY applicable
"""
for r in client.query(q3).result():
    print(f"  applicable={r.applicable}: {r.docs} docs, {r.amount or 0:,.2f}")
