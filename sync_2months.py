"""
Загрузка производственных этапов за 2 месяца
============================================
"""
import json
import requests
import time
import getpass
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

print("📦 Загрузка этапов производства за 2 месяца")
print("=" * 50)

# Токен
token = getpass.getpass("API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# Период - последний год
end_date = datetime.now()
start_date = end_date - timedelta(days=365)

print(f"\n📅 Период: {start_date.strftime('%Y-%m-%d')} — {end_date.strftime('%Y-%m-%d')}")

# Загружаем этапы
all_stages = []
offset = 0
limit = 100

print("\n🔄 Загрузка этапов...")

while True:
    url = f"{API_BASE}/entity/productionstagecompletion"
    params = {
        "filter": f"moment>{start_date.strftime('%Y-%m-%d')};moment<{end_date.strftime('%Y-%m-%d')}",
        "expand": "materials,products",
        "limit": limit,
        "offset": offset
    }
    
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=60)
        if resp.status_code != 200:
            print(f"   ❌ Ошибка: {resp.status_code}")
            break
        
        data = resp.json()
        rows = data.get("rows", [])
        
        if not rows:
            break
        
        # Преобразуем данные
        for stage in rows:
            stage["materials_rows"] = stage.get("materials", {}).get("rows", [])
            stage["products_rows"] = stage.get("products", {}).get("rows", [])
        
        all_stages.extend(rows)
        
        print(f"   {len(all_stages)} загружено...")
        
        if len(rows) < limit:
            break
        
        offset += limit
        time.sleep(0.3)  # Пауза для API
        
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        break

print(f"\n✅ Загружено этапов: {len(all_stages)}")

# Сохраняем
with open(DATA_DIR / "stages_full.json", "w", encoding="utf-8") as f:
    json.dump(all_stages, f, ensure_ascii=False, indent=2)

print(f"💾 Сохранено в stages_full.json")

# Загружаем себестоимость
print("\n💰 Загрузка себестоимости...")

stage_ids = [s["id"] for s in all_stages]
costs_loaded = 0

for i, stage_id in enumerate(stage_ids):
    url = f"{API_BASE}/entity/productionstagecompletion/{stage_id}"
    
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            # Находим этап и добавляем себестоимость
            for stage in all_stages:
                if stage["id"] == stage_id:
                    stage["cost"] = data.get("cost")
                    stage["materialsCost"] = data.get("materialsCost")
                    stage["labourCost"] = data.get("labourCost")
                    stage["processingCost"] = data.get("processingCost")
                    costs_loaded += 1
                    break
        elif resp.status_code == 429:
            time.sleep(5)
            continue
    except:
        pass
    
    if (i + 1) % 50 == 0:
        print(f"   {i+1}/{len(stage_ids)} ({costs_loaded} успешно)")
        # Промежуточное сохранение
        with open(DATA_DIR / "stages_full.json", "w", encoding="utf-8") as f:
            json.dump(all_stages, f, ensure_ascii=False, indent=2)
        time.sleep(0.3)

# Финальное сохранение
with open(DATA_DIR / "stages_full.json", "w", encoding="utf-8") as f:
    json.dump(all_stages, f, ensure_ascii=False, indent=2)

print(f"\n✅ Готово!")
print(f"   Этапов: {len(all_stages)}")
print(f"   С себестоимостью: {costs_loaded}")
