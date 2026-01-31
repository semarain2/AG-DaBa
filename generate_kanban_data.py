# -*- coding: utf-8 -*-
"""Generate Kanban Data - All Models + GP Logic + Filters"""
from google.cloud import bigquery
from google.oauth2 import service_account
import json
import os
import sys
import datetime
import re

# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')

# Config
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = os.path.join(BASE_DIR, 'kanban103', 'data.json')
CREDS_FILE = os.path.join(BASE_DIR, 'moysklad-cloudreports-8efe83c5bf94.json')

# Defined Stages (Columns)
STAGES_CONFIG = [
    {"id": "cut", "name": "Раскрой (Многопил)", "keywords": ["Многопил", "Раскрой", "Пила"]},
    {"id": "format", "name": "Форматка", "keywords": ["Форматка", "форматке"]},
    {"id": "cnc", "name": "ЧПУ (Фрезеровка)", "keywords": ["ЧПУ", "Фрезер", "Долбежный", "CNC"]},
    {"id": "skin", "name": "Скин / Пресс", "keywords": ["Скин", "Пресс", "Каркас"]},
    {"id": "grind", "name": "Шлифовка", "keywords": ["Шлиф"]},
    {"id": "paint", "name": "Покраска", "keywords": ["Покраска", "Эмаль", "Грунт", "Малярка"]},
    {"id": "assembly", "name": "Сборка", "keywords": ["Сборка", "Соборка"]}, 
    {"id": "pack", "name": "Упаковка", "keywords": ["Упаковка"]},
    {"id": "check", "name": "ОТК / Проверка", "keywords": ["проверка", "ОТК"]},
    {"id": "finished", "name": "Готово (Склад ГП)", "keywords": []}, 
    {"id": "active", "name": "В работе (Общ)", "keywords": []} # Fallback
]

def extract_model(text):
    """
    Extract model number from the text.
    Model is ONLY valid if it starts with "М" or "M" (Cyrillic/Latin).
    Examples:
    - "М103" or "M103" -> "103"  
    - "М502/4" -> "502"
    - "М355" -> "355"
    - Just "355" or "Полотно 355" -> "Прочее" (no М prefix = not a model)
    """
    # Check for "M" or "М" (Cyrillic) prefix followed by digits
    # Patterns: М103, M355, М502/4, М323,329,320
    match = re.search(r'[МM](\d{3})(?:/\d+)?', text)
    if match:
        return match.group(1)
    
    # Special 4-digit models like M2008
    match = re.search(r'[МM](2008)\b', text)
    if match:
        return match.group(1)
            
    return "Прочее"

def main():
    print("="*60)
    print("GENERATING FULL KANBAN DATA (2025 ONLY)")
    print("="*60)
    
    try:
        creds = service_account.Credentials.from_service_account_file(CREDS_FILE)
        client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)
    except Exception as e:
        print(f"Error connecting to BigQuery: {e}")
        return

    # 1. Stores Cache (to find GP stores)
    print("Fetching Stores...")
    stores_map = {}
    try:
        q_stores = "SELECT id, name FROM `moysklad-cloudreports.MoiSklad.brv_store`"
        for r in client.query(q_stores).result():
            stores_map[r.id] = r.name
    except Exception as e:
        print(f"Warning: Could not fetch stores: {e}")

    # 2. Fetch Tasks (All Models, Recent)
    # Joining with products table to get content info
    q_tasks = """
    SELECT 
        pt.id,
        pt.name,
        pt.moment,
        pt.updated,
        pt.state, -- Added state
        pt.productsStore, -- Link to store
        STRING_AGG(p.name, '; ') as product_names,
        SUM(SAFE_CAST(ptp.planQuantity AS FLOAT64)) as quantity,
        SUM(SAFE_CAST(p.buyPrice AS FLOAT64) / 100 * SAFE_CAST(ptp.planQuantity AS FLOAT64)) as total_cost
    FROM `moysklad-cloudreports.MoiSklad.brv_productiontask` pt
    LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_productiontask_products` ptp
        ON pt.id = ptp.entity_id
    LEFT JOIN `moysklad-cloudreports.MoiSklad.brv_product` p
        ON REGEXP_EXTRACT(ptp.assortment, r'product/([^/]+)') = p.id
    WHERE 
        pt.applicable = 'true'
        AND pt.moment >= '2025-09-01' -- Limit to last ~4 months (assuming current is Jan 2026)
    GROUP BY pt.id, pt.name, pt.moment, pt.updated, pt.state, pt.productsStore
    ORDER BY pt.moment DESC
    """
    
    tasks_list = []
    
    # Track stats
    stats = {
        "active": 0,
        "finished": 0,
        "models": set()
    }
    
    current_date = datetime.datetime.now().date()
    
    print("Fetching Production Tasks...")
    try:
        results = client.query(q_tasks).result()
        for r in results:
            name = r.name or ""
            
            # Date Parsing
            if isinstance(r.moment, str):
                moment_str = r.moment[:10]
                moment_date = datetime.datetime.strptime(moment_str, "%Y-%m-%d").date()
            else:
                moment_date = r.moment.date()
                
            # Content Parsing
            prod_names = r.product_names or ""
            # Truncate content if too long
            content_preview = prod_names[:100] + "..." if len(prod_names) > 100 else prod_names
            
            # Determine Model
            model = extract_model(name + " " + prod_names)
            stats['models'].add(model)
            
            # Determine Store Name
            store_name = ""
            if r.productsStore:
                store_id = r.productsStore.split('/')[-1]
                store_name = stores_map.get(store_id, "")
            
            # Match state ID from step 347 (Confirmed "Completed" state)
            COMPLETED_STATE_ID = "1d4e2758-f2e6-11ec-0a80-0c6000219020"
            
            # State Analysis (Debug)
            state_id_raw = r.state or "None"
            state_uuid = state_id_raw.split('/')[-1] if state_id_raw else "None"
            
            # FILTER: Exclude Completed Tasks
            if state_uuid == COMPLETED_STATE_ID:
                continue

            # Determine Stage
            stage_id = "active"
            
            # Calculate days active
            days_since = (current_date - moment_date).days

            # Check if Finished (GP Store OR "ГП" in name)
            is_finished = False
            if "ГП" in store_name or "G P" in store_name or "Готовая" in store_name or " ГП" in name:
                stage_id = "finished"
                is_finished = True
                
                # OPTIMIZATION: Only keep FINISHED tasks from the last 3 days
                if days_since > 3:
                    continue
                    
                stats['finished'] += 1
            else:
                # Check keywords
                for s in STAGES_CONFIG:
                    if s['id'] == 'finished': continue
                    for kw in s['keywords']:
                        if kw.lower() in name.lower():
                            stage_id = s['id']
                            break
                    if stage_id != "active":
                        break
                stats['active'] += 1

            # Cost from buyPrice * quantity
            cost = float(r.total_cost or 0)
            
            # Extract doc number
            parts = name.split()
            doc_no = parts[0] if parts and parts[0].isdigit() else ""

            task_obj = {
                "id": str(r.id),
                "name": name,
                "doc_no": doc_no,
                "model": model,
                "stage_id": stage_id,
                "stage_name": next((s['name'] for s in STAGES_CONFIG if s['id'] == stage_id), "Unknown"),
                "store_name": store_name,
                "content": content_preview,
                "start_date": str(moment_date),
                "cost": cost,
                "days_in_stage": days_since, # Use calculated days
                "isActive": not is_finished,
                "history": [],
                "quantity": r.quantity or 1,
                "moysklad_url": f"https://online.moysklad.ru/app/#productiontask/edit?id={r.id}"
            }
            
            tasks_list.append(task_obj)
            
    except Exception as e:
        print(f"Error executing query: {e}")

    # 3. Fetch Completions (Fact) - через assortment
    # Связь: brv_productiontask_products.assortment = brv_productionstagecompletion_products.assortment
    print("Fetching Stage Completions...")
    completions_map = {} # { task_id: completed_qty }
    try:
        q_compl = """
        SELECT 
            tp.entity_id as task_id,
            SUM(SAFE_CAST(cp.producedQuantity AS FLOAT64)) as total_completed
        FROM `moysklad-cloudreports.MoiSklad.brv_productiontask_products` tp
        JOIN `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products` cp
            ON tp.assortment = cp.assortment
        WHERE tp.event_moment >= '2025-09-01'
        GROUP BY tp.entity_id
        """
        for r in client.query(q_compl).result():
            if r.task_id:
                completions_map[r.task_id] = r.total_completed or 0
    except Exception as e:
        print(f"Warning: Could not fetch completions: {e}")

    # 4. Reconcile and Filter
    final_tasks_list = []
    
    for t in tasks_list:
        uuid = t['id']
        plan_qty = float(t['quantity'])
        fact_qty = float(completions_map.get(uuid, 0))
        remaining_qty = plan_qty - fact_qty
        
        # Logic: 
        # If remaining <= 0, it means the task is effectively done 
        # (even if MoySklad state isn't "Completed").
        # However, for the dashboard, maybe we still want to see them in "Finished" column?
        # User requirement: "Verified with stage completions"
        
        t['fact_quantity'] = fact_qty
        t['remaining_quantity'] = remaining_qty
        
        # Override Stage for visually completed tasks
        t['fact_quantity'] = fact_qty
        t['remaining_quantity'] = remaining_qty
        
        # NOTE: Completion tracking via assortment join is BROKEN (aggregates across all tasks)
        # Temporarily disabled until proper task-level completion tracking is implemented
        # Logic: Hide tasks where Remaining <= 0 (User Request)
        # if remaining_qty <= 0.01 and t['stage_id'] != 'finished':
        #      # Skip this task effectively hiding it
        #      continue
             
        final_tasks_list.append(t)
        
    tasks_list = final_tasks_list

    # Recalculate stats after filtering
    active_count = sum(1 for t in tasks_list if t['stage_id'] != 'finished')
    finished_count = sum(1 for t in tasks_list if t['stage_id'] == 'finished')

    # Calculate column stats
    columns_out = []
    total_tasks = len(tasks_list)
    print(f"Processed {total_tasks} tasks (Active: {active_count}).")
    
    for s in STAGES_CONFIG:
        col_tasks = [t for t in tasks_list if t['stage_id'] == s['id']]
        count = len(col_tasks)
        
        # Bottleneck logic (skip for finished)
        is_bottleneck = False
        if s['id'] != 'finished' and active_count > 0:
             # If stage has > 30% of ACTIVE tasks
             if (count / active_count) > 0.30:
                 is_bottleneck = True
            
        columns_out.append({
            "id": s['id'],
            "name": s['name'],
            "avg_daily": 0, 
            "load_percent": min(100, int(count / 10 * 100)) if s['id'] != 'finished' else 0, 
            "is_bottleneck": is_bottleneck,
            "count": count
        })

    # Collect models from final filtered tasks only
    final_models = set(t['model'] for t in tasks_list)

    final_data = {
        "columns": columns_out,
        "tasks": tasks_list,
        "models": sorted(list(final_models)), # List of models with active tasks
        "stats": {
            "active": active_count,
            "finished": finished_count
        }
    }
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
        
    print(f"Done! Saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
