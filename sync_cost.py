"""
Инкрементальная загрузка себестоимости для этапов производства
===============================================================
Берёт ID из stages_full.json и дозагружает поля себестоимости
"""
import json
import requests
import time
import getpass
from pathlib import Path

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

print("💰 Загрузка себестоимости для этапов производства")
print("=" * 50)

# Токен
token = getpass.getpass("API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# Загружаем существующие этапы
print("\n📂 Загружаем существующие данные...")
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

print(f"   Найдено этапов: {len(stages)}")

# Собираем ID
stage_ids = [s["id"] for s in stages]

# Функция для получения данных этапа с себестоимостью
def fetch_stage_cost(stage_id, retries=3):
    url = f"{API_BASE}/entity/productionstagecompletion/{stage_id}"
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "id": stage_id,
                    "cost": data.get("cost"),  # Себестоимость всего
                    "processingCost": data.get("processingCost"),  # Затраты на обработку
                    "materialsCost": data.get("materialsCost"),  # Себестоимость материалов
                    "labourCost": data.get("labourCost"),  # Оплата труда
                }
            elif resp.status_code == 429:  # Rate limit
                time.sleep(5)
            else:
                print(f"   ⚠️ {stage_id}: {resp.status_code}")
                return None
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2)
            else:
                print(f"   ❌ {stage_id}: {e}")
                return None
    return None

# Загружаем себестоимость
print("\n🔄 Загрузка себестоимости...")
costs = {}
total = len(stage_ids)

for i, stage_id in enumerate(stage_ids):
    cost_data = fetch_stage_cost(stage_id)
    if cost_data:
        costs[stage_id] = cost_data
    
    if (i + 1) % 20 == 0:
        print(f"   {i+1}/{total} ({len(costs)} успешно)")
        time.sleep(0.5)  # Небольшая пауза для API

print(f"\n✅ Загружено: {len(costs)} из {total}")

# Обновляем этапы
print("\n📝 Обновление данных...")
updated = 0
for stage in stages:
    if stage["id"] in costs:
        cost_data = costs[stage["id"]]
        stage["cost"] = cost_data.get("cost")
        stage["processingCost"] = cost_data.get("processingCost")
        stage["materialsCost"] = cost_data.get("materialsCost")
        stage["labourCost"] = cost_data.get("labourCost")
        updated += 1

# Сохраняем
with open(DATA_DIR / "stages_full.json", "w", encoding="utf-8") as f:
    json.dump(stages, f, ensure_ascii=False, indent=2)

print(f"   Обновлено этапов: {updated}")

# Показываем пример
if updated > 0:
    example = next((s for s in stages if s.get("materialsCost")), None)
    if example:
        print(f"\n📋 Пример:")
        print(f"   {example.get('name', '?')}")
        print(f"   Себес. материалов: {example.get('materialsCost')}")
        print(f"   Труд: {example.get('labourCost')}")
        print(f"   Итого: {example.get('cost')}")

print("\n✅ Готово!")
