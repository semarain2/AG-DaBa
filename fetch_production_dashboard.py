"""
Генерация данных для Production Dashboard
=========================================
Создаёт JSON файл с агрегированными production данными
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
OUTPUT_FILE = Path("e:/AG/Big Query Da analytic/production_dashboard/production_data.json")

OUTPUT_FILE.parent.mkdir(exist_ok=True)

print("📊 Генерация данных для Production Dashboard...")

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(project=PROJECT_ID, credentials=creds)

result = {}

# 1. Ежедневная статистика по заданиям
print("  📅 Ежедневная статистика заданий...")
query = f"""
SELECT 
  DATE(TIMESTAMP(moment)) as date,
  COUNT(*) as tasks_count,
  COUNT(DISTINCT name) as unique_tasks
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_2m`
WHERE moment IS NOT NULL
GROUP BY 1
ORDER BY 1
"""
daily_tasks = [dict(row) for row in client.query(query).result()]
for row in daily_tasks:
    row['date'] = str(row['date'])
result['daily_tasks'] = daily_tasks
print(f"    {len(daily_tasks)} дней")

# 2. Ежедневная статистика этапов
print("  📅 Ежедневная статистика этапов...")
query = f"""
SELECT 
  DATE(TIMESTAMP(moment)) as date,
  COUNT(*) as stages_count,
  SUM(SAFE_CAST(productionVolume as FLOAT64)) as total_volume,
  SUM(SAFE_CAST(labourUnitCost as FLOAT64) * SAFE_CAST(productionVolume as FLOAT64)) as total_labour_cost,
  SUM(CASE WHEN SAFE_CAST(defect as STRING) = 'true' THEN SAFE_CAST(productionVolume as FLOAT64) ELSE 0 END) as defect_volume
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m`
WHERE moment IS NOT NULL
GROUP BY 1
ORDER BY 1
"""
daily_stages = [dict(row) for row in client.query(query).result()]
for row in daily_stages:
    row['date'] = str(row['date'])
result['daily_stages'] = daily_stages
print(f"    {len(daily_stages)} дней")

# 3. Расход материалов по дням (через join)
print("  📦 Ежедневный расход материалов...")
query = f"""
SELECT 
  DATE(TIMESTAMP(c.moment)) as date,
  COUNT(*) as material_lines,
  SUM(SAFE_CAST(m.consumedQuantity as FLOAT64)) as total_consumed
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials_2m` m
JOIN `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m` c ON m.parent_id = c.id
WHERE c.moment IS NOT NULL
GROUP BY 1
ORDER BY 1
"""
daily_materials = [dict(row) for row in client.query(query).result()]
for row in daily_materials:
    row['date'] = str(row['date'])
result['daily_materials'] = daily_materials
print(f"    {len(daily_materials)} дней")

# 4. Общие KPI
print("  📈 Общие KPI...")
query = f"""
SELECT 
  COUNT(*) as total_tasks,
  COUNT(DISTINCT name) as unique_task_names
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_2m`
"""
row = list(client.query(query).result())[0]
result['kpi'] = {
    'total_tasks': row.total_tasks,
    'unique_task_names': row.unique_task_names
}

query = f"""
SELECT 
  COUNT(*) as total_stages,
  SUM(SAFE_CAST(productionVolume as FLOAT64)) as total_volume,
  SUM(SAFE_CAST(labourUnitCost as FLOAT64) * SAFE_CAST(productionVolume as FLOAT64)) as total_labour_cost,
  SUM(CASE WHEN SAFE_CAST(defect as STRING) = 'true' THEN 1 ELSE 0 END) as defect_stages
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m`
"""
row = list(client.query(query).result())[0]
result['kpi'].update({
    'total_stages': row.total_stages,
    'total_volume': float(row.total_volume or 0),
    'total_labour_cost': float(row.total_labour_cost or 0),
    'defect_stages': row.defect_stages
})

query = f"""
SELECT 
  COUNT(*) as total_material_lines,
  SUM(SAFE_CAST(consumedQuantity as FLOAT64)) as total_consumed
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials_2m`
"""
row = list(client.query(query).result())[0]
result['kpi'].update({
    'total_material_lines': row.total_material_lines,
    'total_consumed': float(row.total_consumed or 0)
})

# 5. Топ этапов по объёму
print("  🏆 Топ этапов по объёму...")
query = f"""
SELECT 
  name,
  SUM(SAFE_CAST(productionVolume as FLOAT64)) as volume,
  SUM(SAFE_CAST(labourUnitCost as FLOAT64) * SAFE_CAST(productionVolume as FLOAT64)) as cost
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m`
GROUP BY 1
ORDER BY 2 DESC
LIMIT 20
"""
top_stages = [dict(row) for row in client.query(query).result()]
result['top_stages'] = top_stages
print(f"    {len(top_stages)} этапов")

# Добавляем метаданные
result['meta'] = {
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'period': 'last_2_months'
}

# Сохраняем
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"\n✅ Данные сохранены в {OUTPUT_FILE}")
print(f"   KPI: {result['kpi']['total_tasks']} заданий, {result['kpi']['total_stages']} этапов")
