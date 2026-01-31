# -*- coding: utf-8 -*-
"""Check fact quantities for active M502/M323 etc tasks"""
from google.cloud import bigquery
from google.oauth2 import service_account
import re

CREDS_FILE = r"e:\AG\Big Query Da analytic\moysklad-cloudreports-8efe83c5bf94.json"
COMPLETED_STATE_ID = "1d4e2758-f2e6-11ec-0a80-0c6000219020"

def extract_model(text):
    # Check for "Полотно XXX"
    match = re.search(r'[Пп]олотно\s+(\d{3})', text)
    if match:
        return match.group(1)
    # Check for "МXXX"
    match = re.search(r'(?:^|\s)[МM](?:одель)?\s?([0-9]{2,4})\b', text, re.IGNORECASE)
    if match:
        return match.group(1)
    return "Прочее"

def main():
    creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
    client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)
    
    # Get active tasks with these models
    q_tasks = """
    SELECT 
        pt.id,
        pt.name,
        pt.state,
        SUM(SAFE_CAST(ptp.planQuantity AS FLOAT64)) as plan_qty
    FROM `moysklad-cloudreports.MoiSklad.brv_productiontask` pt
    LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_productiontask_products` ptp
        ON pt.id = ptp.entity_id
    WHERE 
        pt.applicable = 'true'
        AND pt.moment >= '2025-01-01'
        AND (
            LOWER(pt.name) LIKE '%м502%'
            OR LOWER(pt.name) LIKE '%м508%'
            OR LOWER(pt.name) LIKE '%м355%'
            OR LOWER(pt.name) LIKE '%м323%'
            OR LOWER(pt.name) LIKE '%м325%'
            OR LOWER(pt.name) LIKE '%м538%'
        )
    GROUP BY pt.id, pt.name, pt.state
    """
    
    # Get completions
    q_completions = """
    SELECT 
        ptp.entity_id as task_id,
        SUM(SAFE_CAST(scp.producedQuantity AS FLOAT64)) as fact_qty
    FROM `moysklad-cloudreports.MoiSklad.brv_productiontask_products` ptp
    JOIN `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products` scp
        ON ptp.assortment = scp.assortment
    GROUP BY ptp.entity_id
    """
    
    completions = {}
    for r in client.query(q_completions).result():
        completions[r.task_id] = r.fact_qty or 0
    
    print("Task Analysis for M502/M323/M355/M508/M325/M538:")
    print("="*90)
    
    active_count = 0
    for r in client.query(q_tasks).result():
        state_uuid = r.state.split('/')[-1] if r.state else "None"
        if state_uuid == COMPLETED_STATE_ID:
            continue # Skip completed
            
        model = extract_model(r.name)
        plan = r.plan_qty or 0
        fact = completions.get(r.id, 0)
        remaining = plan - fact
        
        status = "✅ ПОКАЗАТЬ" if remaining > 0.01 else "❌ СКРЫТ (remaining≤0.01)"
        
        print(f"[{model}] {r.name[:50]}")
        print(f"  plan={plan:.1f}, fact={fact:.1f}, remaining={remaining:.1f} => {status}")
        print()
        active_count += 1
    
    print(f"\nTotal active non-completed tasks: {active_count}")

if __name__ == "__main__":
    main()
