# -*- coding: utf-8 -*-
"""Simple comparison"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'

targets = {
    '2025-06': 13579060.98,
    '2025-07': 20381577.44,
    '2025-08': 15685229.00,
}

print("=" * 70)
print("DEMAND vs MoySklad P&L - Данели Продажи")
print("=" * 70)

for month, target in targets.items():
    year, mon = month.split('-')
    start = f"{year}-{mon}-01"
    end_mon = int(mon) + 1
    end_year = int(year)
    if end_mon > 12:
        end_mon = 1
        end_year += 1
    end = f"{end_year}-{end_mon:02d}-01"
    
    # Demand
    q = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_demand`
    WHERE applicable = 'true' 
        AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    demand = 0
    for r in client.query(q).result():
        demand = r.amount or 0
    
    diff = target - demand
    pct = (diff / target) * 100 if target else 0
    
    print(f"\n{month}:")
    print(f"  Demand:     {demand:>15,.2f}")
    print(f"  MoySklad:   {target:>15,.2f}")
    print(f"  Difference: {diff:>15,.2f} ({pct:+.1f}%)")
