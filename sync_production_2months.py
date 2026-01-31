"""
Синхронизация Production данных за последние 2 месяца
=====================================================
С промежуточным сохранением в файлы и retry для BigQuery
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
DATA_DIR.mkdir(exist_ok=True)

# Фильтр: последние 2 месяца
TWO_MONTHS_AGO = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d 00:00:00")

print(f"""
╔══════════════════════════════════════════════════════════════╗
║     PRODUCTION DATA SYNC - Последние 2 месяца                ║
║     Фильтр: moment >= {TWO_MONTHS_AGO}                   ║
╚══════════════════════════════════════════════════════════════╝
""")

# Токен
token = getpass("Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

# BigQuery
creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def api_get(endpoint, params=None, retries=5):
    """GET с retry"""
    for attempt in range(retries):
        try:
            time.sleep(0.2)
            resp = requests.get(f"{API_BASE}{endpoint}", headers=headers, params=params, timeout=60)
            if resp.status_code == 429:
                wait = int(resp.headers.get("X-Lognex-Retry-After", 5000)) / 1000
                print(f"  Rate limit, пауза {wait:.0f}с...")
                time.sleep(wait + 2)
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < retries - 1:
                print(f"  ⚠ Retry {attempt+1}/{retries}...")
                time.sleep(10 * (attempt + 1))
            else:
                raise
    return {"rows": []}

def fetch_all(endpoint, filter_param=None):
    """Получить все записи с пагинацией"""
    all_rows = []
    offset = 0
    while True:
        params = {"limit": 1000, "offset": offset}
        if filter_param:
            params["filter"] = filter_param
        data = api_get(endpoint, params)
        rows = data.get("rows", [])
        if not rows:
            break
        all_rows.extend(rows)
        print(f"    {len(all_rows)} записей...")
        if len(rows) < 1000:
            break
        offset += 1000
    return all_rows

def fetch_nested(parent_ids, parent_endpoint, nested_endpoint, name):
    """Получить вложенные данные"""
    all_nested = []
    total = len(parent_ids)
    for i, pid in enumerate(parent_ids):
        try:
            data = api_get(f"{parent_endpoint}/{pid}{nested_endpoint}", {"limit": 1000})
            rows = data.get("rows", [])
            for row in rows:
                row["parent_id"] = pid
            all_nested.extend(rows)
        except:
            pass
        
        if (i + 1) % 50 == 0:
            print(f"    {i+1}/{total} → {len(all_nested)} {name}")
            time.sleep(1)
    
    return all_nested

def transform(row):
    """Трансформация для BigQuery"""
    result = {"event_moment": datetime.now(timezone.utc).isoformat()}
    for k, v in row.items():
        if k == "meta":
            continue
        if isinstance(v, dict):
            result[k] = v.get("meta", {}).get("href", json.dumps(v, ensure_ascii=False))
        elif isinstance(v, (list, bool)):
            result[k] = json.dumps(v, ensure_ascii=False)
        elif v is not None:
            result[k] = str(v)
        else:
            result[k] = ""
    return result

def save_to_file(filename, rows):
    """Сохранение в JSON файл"""
    filepath = DATA_DIR / f"{filename}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"  💾 Сохранено в {filepath.name}")
    return filepath

def save_to_bq(table_name, rows, retries=3):
    """Сохранение в BigQuery с retry"""
    if not rows:
        print(f"  ⚠ Нет данных для {table_name}")
        return
    
    transformed = [transform(row) for row in rows]
    full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    
    for attempt in range(retries):
        try:
            print(f"  📤 Загрузка {len(transformed)} записей в {table_name}...")
            job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE", autodetect=True)
            job = bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
            job.result()
            print(f"  ✅ {table_name}: {len(transformed)} записей")
            return True
        except Exception as e:
            print(f"  ⚠ Ошибка BigQuery: {e}")
            if attempt < retries - 1:
                print(f"  Retry {attempt+1}/{retries} через 10 сек...")
                time.sleep(10)
            else:
                print(f"  ❌ Не удалось загрузить {table_name}")
                return False

# === ТЕСТ СОЕДИНЕНИЯ ===
print("🔗 Проверка соединения...", end=" ")
api_get("/entity/employee", {"limit": 1})
print("OK\n")

# === 1. PRODUCTIONTASK ===
print("=" * 60)
print("📦 PRODUCTIONTASK (за 2 месяца)")
print("=" * 60)

filter_date = f"moment>={TWO_MONTHS_AGO}"
print(f"  Фильтр: {filter_date}")
print("  Загрузка основных данных...")
tasks = fetch_all("/entity/productiontask", filter_date)
print(f"  ✓ {len(tasks)} заданий")

if tasks:
    save_to_file("productiontask", tasks)
    save_to_bq("brv_productiontask_2m", tasks)
    
    task_ids = [t["id"] for t in tasks]
    
    # Products
    print("\n  Загрузка products...")
    products = fetch_nested(task_ids, "/entity/productiontask", "/products", "products")
    print(f"  ✓ {len(products)} products")
    save_to_file("productiontask_products", products)
    save_to_bq("brv_productiontask_products_2m", products)
    
    # ProductionRows
    print("\n  Загрузка productionrows...")
    rows = fetch_nested(task_ids, "/entity/productiontask", "/productionrows", "rows")
    print(f"  ✓ {len(rows)} productionrows")
    save_to_file("productiontask_productionrows", rows)
    save_to_bq("brv_productiontask_productionrows_2m", rows)
    
    # Materials
    print("\n  Загрузка materials...")
    materials = fetch_nested(task_ids, "/entity/productiontask", "/materials", "materials")
    print(f"  ✓ {len(materials)} materials")
    if materials:
        save_to_file("productiontask_materials", materials)
        save_to_bq("brv_productiontask_materials_2m", materials)

# === 2. PRODUCTIONSTAGECOMPLETION ===
print("\n" + "=" * 60)
print("📦 PRODUCTIONSTAGECOMPLETION (за 2 месяца)")
print("=" * 60)

print(f"  Фильтр: {filter_date}")
print("  Загрузка основных данных...")
completions = fetch_all("/entity/productionstagecompletion", filter_date)
print(f"  ✓ {len(completions)} записей")

if completions:
    save_to_file("productionstagecompletion", completions)
    save_to_bq("brv_productionstagecompletion_2m", completions)
    
    comp_ids = [c["id"] for c in completions]
    
    # Materials
    print("\n  Загрузка materials...")
    materials = fetch_nested(comp_ids, "/entity/productionstagecompletion", "/materials", "materials")
    print(f"  ✓ {len(materials)} materials")
    save_to_file("productionstagecompletion_materials", materials)
    save_to_bq("brv_productionstagecompletion_materials_2m", materials)
    
    # Products
    print("\n  Загрузка products...")
    products = fetch_nested(comp_ids, "/entity/productionstagecompletion", "/products", "products")
    print(f"  ✓ {len(products)} products")
    if products:
        save_to_file("productionstagecompletion_products", products)
        save_to_bq("brv_productionstagecompletion_products_2m", products)

print("\n" + "=" * 60)
print("✅ ГОТОВО!")
print(f"   Данные сохранены в папку: {DATA_DIR}")
print("=" * 60)
