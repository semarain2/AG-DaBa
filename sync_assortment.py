"""
Sync Assortment (Stock) Data from MoySklad to BigQuery
======================================================
Fetches current stock levels for all products/variants.
Token is read from moysklad_token.txt or prompted.
"""
import requests
import json
import time
from pathlib import Path
from google.cloud import bigquery
from google.oauth2 import service_account

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
TOKEN_FILE = Path("e:/AG/Big Query Da analytic/moysklad_token.txt")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

def get_token():
    """Get MoySklad token from file or prompt"""
    if TOKEN_FILE.exists():
        token = TOKEN_FILE.read_text().strip()
        if token:
            print(f"✓ Token loaded from {TOKEN_FILE.name}")
            return token
    
    from getpass import getpass
    return getpass("Enter MoySklad API token: ").strip()

def get_bq_client():
    """Get BigQuery client"""
    credentials = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    return bigquery.Client(project=PROJECT_ID, credentials=credentials)

def fetch_assortment(token):
    """Fetch all assortment (products + variants with stock info)"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    all_items = []
    offset = 0
    limit = 1000
    
    print("Fetching assortment (stock data)...")
    
    while True:
        url = f"{API_BASE}/entity/assortment"
        params = {
            "limit": limit,
            "offset": offset
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=60)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"  Error: {e}")
            break
            
        data = response.json()
        rows = data.get("rows", [])
        
        if not rows:
            break
            
        all_items.extend(rows)
        print(f"  Loaded {len(all_items)} / {data.get('meta', {}).get('size', '?')} items...")
        
        if len(rows) < limit:
            break
            
        offset += limit
        time.sleep(0.1)
    
    return all_items

def transform_assortment(item):
    """Transform assortment item for BigQuery"""
    meta = item.get("meta", {})
    
    # Extract stock info
    stock = item.get("stock", 0)
    reserve = item.get("reserve", 0)
    in_transit = item.get("inTransit", 0)
    quantity = item.get("quantity", 0)
    
    # Extract product folder
    product_folder = item.get("productFolder", {}).get("meta", {}).get("href", "")
    
    # Extract variant characteristics
    characteristics = item.get("characteristics", [])
    size = ""
    color = ""
    for char in characteristics:
        name = char.get("name", "").lower()
        value = char.get("value", "")
        if "размер" in name or "size" in name:
            size = value
        elif "цвет" in name or "color" in name:
            color = value
    
    return {
        "id": item.get("id", ""),
        "name": item.get("name", ""),
        "code": item.get("code", ""),
        "article": item.get("article", ""),
        "type": meta.get("type", ""),
        "href": meta.get("href", ""),
        "product_folder": product_folder,
        "stock": float(stock) if stock else 0.0,
        "reserve": float(reserve) if reserve else 0.0,
        "in_transit": float(in_transit) if in_transit else 0.0,
        "quantity": float(quantity) if quantity else 0.0,
        "size": size,
        "color": color,
        "sale_price": float(item.get("salePrices", [{}])[0].get("value", 0)) / 100 if item.get("salePrices") else 0.0,
        "buy_price": float(item.get("buyPrice", {}).get("value", 0)) / 100 if item.get("buyPrice") else 0.0,
        "sync_time": time.strftime("%Y-%m-%d %H:%M:%S")
    }

def main():
    print("=" * 60)
    print("SYNC ASSORTMENT (STOCK) DATA")
    print("=" * 60)
    
    token = get_token()
    if not token:
        print("❌ No token provided")
        return
    
    bq_client = get_bq_client()
    
    # Fetch assortment
    items = fetch_assortment(token)
    print(f"\nTotal items fetched: {len(items)}")
    
    if not items:
        print("❌ No items found!")
        return
    
    # Transform data
    print("\nTransforming data...")
    transformed = [transform_assortment(item) for item in items]
    
    # Count types
    types = {}
    for item in transformed:
        t = item["type"]
        types[t] = types.get(t, 0) + 1
    print(f"  Types: {types}")
    
    # Load to BigQuery
    print("\nLoading to BigQuery...")
    table_id = f"{PROJECT_ID}.{DATASET_ID}.brv_assortment"
    
    # WRITE_TRUNCATE - replace entire table (it's a snapshot)
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE",
        autodetect=True
    )
    
    job = bq_client.load_table_from_json(transformed, table_id, job_config=job_config)
    job.result()
    
    print(f"✅ Loaded {len(transformed)} items to brv_assortment")
    print("=" * 60)

if __name__ == "__main__":
    main()
