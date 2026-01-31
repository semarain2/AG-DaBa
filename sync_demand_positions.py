"""
Sync demand positions for December 2025 and January 2026
Fetches positions for all demand documents after November 28, 2025
"""
import requests
import json
import time
from pathlib import Path
from datetime import datetime
from google.cloud import bigquery
from google.oauth2 import service_account

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

def get_token():
    """Get MoySklad token"""
    return input("Enter MoySklad API token: ").strip()

def get_bq_client():
    """Get BigQuery client"""
    credentials = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    return bigquery.Client(project=PROJECT_ID, credentials=credentials)

def fetch_demands_after_date(token, after_date):
    """Fetch all demands after given date"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    all_demands = []
    offset = 0
    limit = 1000
    
    print(f"Fetching demands after {after_date}...")
    
    while True:
        url = f"{API_BASE}/entity/demand"
        params = {
            "limit": limit,
            "offset": offset,
            "filter": f"moment>{after_date}",
            "order": "moment,asc"
        }
        
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        rows = data.get("rows", [])
        if not rows:
            break
            
        all_demands.extend(rows)
        print(f"  Got {len(all_demands)} demands...")
        
        offset += limit
        time.sleep(0.1)
    
    return all_demands

def fetch_positions(token, demand_id, max_retries=3):
    """Fetch positions for a demand with retry logic"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    url = f"{API_BASE}/entity/demand/{demand_id}/positions"
    params = {"limit": 1000}
    
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=60)
            response.raise_for_status()
            data = response.json()
            return data.get("rows", [])
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            if attempt < max_retries - 1:
                wait_time = 5 * (attempt + 1)
                print(f"    ⏳ Retry {attempt + 2}/{max_retries} in {wait_time}s...")
                time.sleep(wait_time)
            else:
                print(f"    ❌ Failed after {max_retries} attempts")
                return []
    return []

def transform_position(pos, demand_id, event_moment):
    """Transform position for BigQuery"""
    return {
        "entity_id": demand_id,
        "event_moment": event_moment,
        "href": pos.get("meta", {}).get("href", ""),
        "id": pos.get("id", ""),
        "accountId": pos.get("accountId", ""),
        "quantity": str(pos.get("quantity", 0)),
        "price": str(pos.get("price", 0)),
        "discount": str(pos.get("discount", 0)),
        "vat": str(pos.get("vat", 0)),
        "vatEnabled": str(pos.get("vatEnabled", False)).lower(),
        "assortment": pos.get("assortment", {}).get("meta", {}).get("href", ""),
        "stock_cost": str(pos.get("stock", {}).get("cost", 0)),
        "overhead": str(pos.get("overhead", 0)),
        "cost": str(pos.get("cost", 0)) if pos.get("cost") else None,
        "attributes": json.dumps(pos.get("attributes", [])) if pos.get("attributes") else None
    }

def main():
    print("=== Sync Demand Positions for December 2025+ ===\n")
    
    token = get_token()
    bq_client = get_bq_client()
    
    # Fetch demands after November 28, 2025
    demands = fetch_demands_after_date(token, "2025-11-28")
    print(f"\nTotal demands found: {len(demands)}")
    
    if not demands:
        print("No demands found!")
        return
    
    # Fetch positions for each demand
    all_positions = []
    for i, demand in enumerate(demands):
        demand_id = demand.get("id")
        moment = demand.get("moment", "")
        
        print(f"  [{i+1}/{len(demands)}] Demand {demand.get('name', demand_id)[:30]}...")
        
        positions = fetch_positions(token, demand_id)
        
        for pos in positions:
            all_positions.append(transform_position(pos, demand_id, moment))
        
        time.sleep(0.1)
    
    print(f"\nTotal positions: {len(all_positions)}")
    
    if not all_positions:
        print("No positions found!")
        return
    
    # Load to BigQuery
    print("\nLoading to BigQuery...")
    table_id = f"{PROJECT_ID}.{DATASET_ID}.brv_demand_positions"
    
    # Use WRITE_APPEND to add new positions
    job_config = bigquery.LoadJobConfig(write_disposition="WRITE_APPEND")
    
    job = bq_client.load_table_from_json(all_positions, table_id, job_config=job_config)
    job.result()
    
    print(f"✅ Loaded {len(all_positions)} positions to brv_demand_positions")

if __name__ == "__main__":
    main()
