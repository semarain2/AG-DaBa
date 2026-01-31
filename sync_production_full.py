"""
ПОЛНАЯ ЗАГРУЗКА PRODUCTION ДАННЫХ - ЭФФЕКТИВНЫЙ СПОСОБ
======================================================
Использует expand для получения всех вложенных данных в одном запросе
"""
import requests
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"
DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
DATA_DIR.mkdir(exist_ok=True)

print("""
╔══════════════════════════════════════════════════════════════╗
║     ПОЛНАЯ ЗАГРУЗКА PRODUCTION С EXPAND                     ║
╚══════════════════════════════════════════════════════════════╝
""")

token = getpass("Token: ")
headers = {"Authorization": f"Bearer {token}", "Accept-Encoding": "gzip"}

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
bq_client = bigquery.Client(project=PROJECT_ID, credentials=creds)

def api_get(endpoint, params=None, retries=5):
    for attempt in range(retries):
        try:
            time.sleep(0.3)
            resp = requests.get(f"{API_BASE}{endpoint}", headers=headers, params=params, timeout=120)
            if resp.status_code == 429:
                wait = int(resp.headers.get("X-Lognex-Retry-After", 5000)) / 1000
                print(f"  Rate limit, пауза {wait:.0f}с...")
                time.sleep(wait + 2)
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < retries - 1:
                print(f"  ⚠ Retry {attempt+1}...")
                time.sleep(10 * (attempt + 1))
            else:
                raise

# Тест
print("🔗 Проверка соединения...", end=" ")
api_get("/entity/employee", {"limit": 1})
print("OK\n")

# Период - последние 5 дней (тест)
date_from = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
print(f"📅 Период: с {date_from}\n")

# =================================================================
# 1. PRODUCTIONSTAGECOMPLETION с EXPAND materials и products
# =================================================================
print("=" * 60)
print("📦 ЗАГРУЗКА productionstagecompletion (с materials и products)")
print("=" * 60)

all_stages = []
offset = 0
limit = 100  # Меньше из-за expand

while True:
    params = {
        "filter": f"moment>={date_from}",
        "expand": "materials,products",  # ← Ключевой параметр!
        "limit": limit,
        "offset": offset
    }
    
    print(f"  Загрузка offset={offset}...", end=" ")
    data = api_get("/entity/productionstagecompletion", params)
    rows = data.get("rows", [])
    
    if not rows:
        print("конец")
        break
    
    for row in rows:
        # Извлекаем вложенные materials
        materials_data = row.get("materials", {})
        if isinstance(materials_data, dict):
            row["materials_rows"] = materials_data.get("rows", [])
        else:
            row["materials_rows"] = []
        
        # Извлекаем вложенные products  
        products_data = row.get("products", {})
        if isinstance(products_data, dict):
            row["products_rows"] = products_data.get("rows", [])
        else:
            row["products_rows"] = []
    
    all_stages.extend(rows)
    print(f"получено {len(rows)}, всего {len(all_stages)}")
    
    if len(rows) < limit:
        break
    offset += limit
    time.sleep(0.5)

print(f"\n✓ Загружено {len(all_stages)} этапов")

# Сохраняем
with open(DATA_DIR / "stages_full.json", "w", encoding="utf-8") as f:
    json.dump(all_stages, f, ensure_ascii=False, indent=2, default=str)
print(f"💾 Сохранено в stages_full.json")

# Считаем вложенные
total_materials = sum(len(s.get("materials_rows", [])) for s in all_stages)
total_products = sum(len(s.get("products_rows", [])) for s in all_stages)
print(f"   Materials внутри: {total_materials}")
print(f"   Products внутри: {total_products}")

# =================================================================
# 2. PRODUCTIONTASK (без expand - не поддерживается)
# =================================================================
print("\n" + "=" * 60)
print("📋 ЗАГРУЗКА productiontask")
print("=" * 60)

all_tasks = []
offset = 0

while True:
    params = {
        "filter": f"moment>={date_from}",
        "limit": limit,
        "offset": offset
    }
    
    print(f"  Загрузка offset={offset}...", end=" ")
    data = api_get("/entity/productiontask", params)
    rows = data.get("rows", [])
    
    if not rows:
        print("конец")
        break
    
    all_tasks.extend(rows)
    print(f"получено {len(rows)}, всего {len(all_tasks)}")
    
    if len(rows) < limit:
        break
    offset += limit
    time.sleep(0.5)

print(f"\n✓ Загружено {len(all_tasks)} заданий")

with open(DATA_DIR / "tasks_full.json", "w", encoding="utf-8") as f:
    json.dump(all_tasks, f, ensure_ascii=False, indent=2, default=str)
print(f"💾 Сохранено в tasks_full.json")

# =================================================================
# ИТОГ
# =================================================================
print("\n" + "=" * 60)
print("✅ ГОТОВО!")
print("=" * 60)
print(f"Этапов: {len(all_stages)} (materials: {total_materials}, products: {total_products})")
print(f"Заданий: {len(all_tasks)}")
print(f"\nФайлы в: {DATA_DIR}")
