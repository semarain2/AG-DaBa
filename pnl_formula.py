# -*- coding: utf-8 -*-
"""Calculate revenue exactly as MoySklad P&L report
Выручка = Отгрузки + Розничные продажи + Комиссия − Возвраты покупателей
"""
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
print("P&L FORMULA: Отгрузки + Розница + Комиссия − Возвраты")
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
    
    results = {}
    
    # 1. Отгрузки (demand)
    q = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_demand`
    WHERE applicable = 'true' AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    for r in client.query(q).result():
        results['demand'] = r.amount or 0
    
    # 2. Розничные продажи (retaildemand)
    q = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_retaildemand`
    WHERE applicable = 'true' AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    try:
        for r in client.query(q).result():
            results['retail'] = r.amount or 0
    except:
        results['retail'] = 0
    
    # 3. Комиссия (commissionreportin)
    q = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_commissionreportin`
    WHERE applicable = 'true' AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    try:
        for r in client.query(q).result():
            results['commission'] = r.amount or 0
    except:
        results['commission'] = 0
    
    # 4. Возвраты покупателей (salesreturn)
    q = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn`
    WHERE applicable = 'true' AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    try:
        for r in client.query(q).result():
            results['returns'] = r.amount or 0
    except:
        results['returns'] = 0
    
    # Calculate P&L revenue
    revenue = results['demand'] + results['retail'] + results['commission'] - results['returns']
    diff = target - revenue
    pct = (diff / target) * 100 if target else 0
    
    print(f"\n{month}:")
    print(f"  Отгрузки:   {results['demand']:>15,.2f}")
    print(f"  Розница:    {results['retail']:>15,.2f}")
    print(f"  Комиссия:   {results['commission']:>15,.2f}")
    print(f"  Возвраты:  -{results['returns']:>15,.2f}")
    print(f"  ----------------------------------------")
    print(f"  ИТОГО:      {revenue:>15,.2f}")
    print(f"  МойСклад:   {target:>15,.2f}")
    print(f"  Разница:    {diff:>15,.2f} ({pct:+.1f}%)")
