"""
Загрузка ТОЛЬКО productionstagecompletion (productiontask уже загружен)
"""
import requests
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"
DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data")

TWO_MONTHS_AGO = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d 00:00:00")

print(f"""
╔══════════════════════════════════════════════════════════════╗
║     PRODUCTIONSTAGECOMPLETION - Последние 2 месяца           ║
╚══════════════════════════════════════════════════════════════╝
""")

token = getpass("Token: ")
headers = {"Authorization": f"Bearer {token}", "Accept-Encoding": "gzip", "Content-Type": "application/json"}

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def api_get(endpoint, params=None):
    for attempt in range(5):
        try:
            time.sleep(0.3)
            resp = requests.get(f"{API_BASE}{endpoint}", headers=headers, params=params, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < 4:
                print(f"  ⚠ Retry...")
                time.sleep(10)
            else:
                raise

def transform(row):
    result = {"event_moment": datetime.now(timezone.utc).isoformat()}
    for k, v in row.items():
        if k == "meta": continue
        if isinstance(v, dict):
            result[k] = v.get("meta", {}).get("href", json.dumps(v, ensure_ascii=False))
        elif isinstance(v, (list, bool)):
            result[k] = json.dumps(v, ensure_ascii=False)
        elif v is not None:
            result[k] = str(v)
        else:
            result[k] = ""
    return result

def save_to_bq(table_name, rows):
    if not rows:
        print(f"  ⚠ Нет данных")
        return
    transformed = [transform(row) for row in rows]
    full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE", autodetect=True)
    job = bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
    job.result()
    print(f"  ✅ {len(transformed)} записей → {table_name}")

# Тест
print("🔗 Проверка...", end=" ")
api_get("/entity/employee", {"limit": 1})
print("OK\n")

# Загрузка основных данных
print("📥 Загрузка productionstagecompletion...")
filter_date = f"moment>={TWO_MONTHS_AGO}"
all_rows = []
offset = 0
while True:
    data = api_get("/entity/productionstagecompletion", {"limit": 1000, "offset": offset, "filter": filter_date})
    rows = data.get("rows", [])
    if not rows: break
    all_rows.extend(rows)
    print(f"   {len(all_rows)} записей...")
    if len(rows) < 1000: break
    offset += 1000

print(f"✓ {len(all_rows)} записей")

if all_rows:
    # Сохраняем в файл
    with open(DATA_DIR / "productionstagecompletion.json", "w", encoding="utf-8") as f:
        json.dump(all_rows, f, ensure_ascii=False, indent=2)
    print("💾 Сохранено в файл")
    
    save_to_bq("brv_productionstagecompletion_2m", all_rows)
    
    # Materials
    print("\n📥 Загрузка materials...")
    all_materials = []
    total = len(all_rows)
    for i, comp in enumerate(all_rows):
        try:
            data = api_get(f"/entity/productionstagecompletion/{comp['id']}/materials", {"limit": 1000})
            rows = data.get("rows", [])
            for row in rows:
                row["parent_id"] = comp["id"]
            all_materials.extend(rows)
        except:
            pass
        if (i+1) % 100 == 0:
            print(f"   {i+1}/{total} → {len(all_materials)} materials")
            time.sleep(1)
    
    print(f"✓ {len(all_materials)} materials")
    if all_materials:
        with open(DATA_DIR / "productionstagecompletion_materials.json", "w", encoding="utf-8") as f:
            json.dump(all_materials, f, ensure_ascii=False, indent=2)
        save_to_bq("brv_productionstagecompletion_materials_2m", all_materials)
    
    # Products
    print("\n📥 Загрузка products...")
    all_products = []
    for i, comp in enumerate(all_rows):
        try:
            data = api_get(f"/entity/productionstagecompletion/{comp['id']}/products", {"limit": 1000})
            rows = data.get("rows", [])
            for row in rows:
                row["parent_id"] = comp["id"]
            all_products.extend(rows)
        except:
            pass
        if (i+1) % 100 == 0:
            print(f"   {i+1}/{total} → {len(all_products)} products")
            time.sleep(1)
    
    print(f"✓ {len(all_products)} products")
    if all_products:
        with open(DATA_DIR / "productionstagecompletion_products.json", "w", encoding="utf-8") as f:
            json.dump(all_products, f, ensure_ascii=False, indent=2)
        save_to_bq("brv_productionstagecompletion_products_2m", all_products)

print("\n" + "=" * 50)
print("✅ ГОТОВО!")
print("=" * 50)
