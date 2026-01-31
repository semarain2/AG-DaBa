# -*- coding: utf-8 -*-
"""Compare specific months with MoySklad"""
from google.cloud import bigquery
from google.oauth2 import service_account
import sys
sys.stdout.reconfigure(encoding='utf-8')

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

DANELI_ID = '6a34e2f3-a274-11e7-7a69-9711001073d1'

# MoySklad targets
targets = {
    '2025-06': 13579060.98,
    '2025-07': 20381577.44,
    '2025-08': 15685229.00,
}

print("=" * 70)
print("COMPARING Данели Продажи: BigQuery vs MoySklad")
print("=" * 70)

for month, target in targets.items():
    year, mon = month.split('-')
    start = f"{year}-{mon}-01"
    end = f"{year}-{int(mon)+1:02d}-01" if int(mon) < 12 else f"{int(year)+1}-01-01"
    
    # Paymentin
    q_pay = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_paymentin`
    WHERE applicable = 'true' 
        AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    pay = 0
    for r in client.query(q_pay).result():
        pay = r.amount or 0
    
    # Salesreturn
    q_ret = f"""
    SELECT SUM(SAFE_CAST(sum AS FLOAT64))/100 as amount
    FROM `moysklad-cloudreports.MoiSklad.brv_salesreturn`
    WHERE applicable = 'true' 
        AND moment >= '{start}' AND moment < '{end}'
        AND REGEXP_EXTRACT(organization, r'organization/([^/]+)') = '{DANELI_ID}'
    """
    ret = 0
    for r in client.query(q_ret).result():
        ret = r.amount or 0
    
    net = pay - ret
    diff = target - net
    pct = (diff / target) * 100 if target else 0
    
    print(f"\n{month}:")
    print(f"  Paymentin:  {pay:>15,.2f}")
    print(f"  Returns:    {ret:>15,.2f}")
    print(f"  Net:        {net:>15,.2f}")
    print(f"  MoySklad:   {target:>15,.2f}")
    print(f"  Difference: {diff:>15,.2f} ({pct:.1f}%)")
