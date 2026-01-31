# -*- coding: utf-8 -*-
"""Monthly profit: paymentin minus salesreturn (like MoySklad P&L)"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

print("=" * 70)
print("MONTHLY REVENUE (paymentin - salesreturn)")
print("=" * 70)

# Get paymentin by month and org
q_pay = """
SELECT 
    EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as year,
    EXTRACT(MONTH FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as month,
    o.name as organization,
    SUM(SAFE_CAST(d.sum AS FLOAT64))/100 as revenue
FROM `moysklad-cloudreports.MoiSklad.brv_paymentin` d
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_organization` o 
    ON REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = o.id
WHERE d.applicable = 'true' AND d.moment >= '2023-01-01'
GROUP BY year, month, organization
"""

# Get salesreturn by month and org
q_ret = """
SELECT 
    EXTRACT(YEAR FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as year,
    EXTRACT(MONTH FROM PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%E*S', d.moment)) as month,
    o.name as organization,
    SUM(SAFE_CAST(d.sum AS FLOAT64))/100 as returns
FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn` d
LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_organization` o 
    ON REGEXP_EXTRACT(d.organization, r'organization/([^/]+)') = o.id
WHERE d.applicable = 'true' AND d.moment >= '2023-01-01'
GROUP BY year, month, organization
"""

print("Loading paymentin...")
payments = {}
for r in client.query(q_pay).result():
    key = (r.year, r.month, r.organization or 'Неизвестно')
    payments[key] = r.revenue or 0

print("Loading salesreturn...")
returns = {}
for r in client.query(q_ret).result():
    key = (r.year, r.month, r.organization or 'Неизвестно')
    returns[key] = r.returns or 0

# Calculate net revenue
print("Calculating net revenue...")
monthly_data = []
orgs_set = set()

for key, pay in payments.items():
    year, month, org = key
    ret = returns.get(key, 0)
    net = pay - ret
    orgs_set.add(org)
    monthly_data.append({
        'month': f"{year}-{month:02d}",
        'year': int(year),
        'month_num': int(month),
        'organization': org,
        'revenue': float(net),
        'orders': 0
    })

# Calculate totals (all orgs)
totals = {}
for row in monthly_data:
    key = row['month']
    if key not in totals:
        totals[key] = {'revenue': 0, 'year': row['year'], 'month_num': row['month_num']}
    totals[key]['revenue'] += row['revenue']

total_data = [
    {'month': k, 'year': v['year'], 'month_num': v['month_num'], 
     'organization': 'Все организации', 'revenue': v['revenue'], 'orders': 0}
    for k, v in sorted(totals.items())
]

all_data = total_data + monthly_data

# Save
output_path = r"e:\AG\Big Query Da analytic\dashboard\data\monthly_profit.json"
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump({
        'last_updated': '2026-01-07',
        'organizations': ['Все организации'] + sorted(list(orgs_set)),
        'data': all_data
    }, f, ensure_ascii=False, indent=2)

print(f"\nRecords: {len(all_data)}")
print(f"Saved to: {output_path}")

# Show Aug 2025 comparison
for row in all_data:
    if row['month'] == '2025-08' and row['organization'] == 'Все организации':
        print(f"\nAugust 2025 Total: {row['revenue']:,.0f}")
        print(f"MoySklad target: 19,928,344")
        print(f"Difference: {19928344 - row['revenue']:,.0f}")
