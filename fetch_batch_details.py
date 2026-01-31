"""
Генерация детальных данных по производственным партиям
======================================================
Показывает: партия → продукты → материалы → время → стоимость
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
OUTPUT_FILE = Path("e:/AG/Big Query Da analytic/production_dashboard/batch_details.json")

print("📊 Генерация детальных данных по партиям...")

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(project=PROJECT_ID, credentials=creds)

result = {}

# 1. Список производственных заданий с датами и продуктами
print("  📅 Загрузка заданий с продуктами...")
query = f"""
SELECT 
  t.id,
  t.name as task_name,
  DATE(TIMESTAMP(t.moment)) as date,
  t.productionStart,
  t.productionEnd,
  
  -- Продукты
  p.id as product_line_id,
  p.planQuantity,
  v.name as product_name,
  v.code as product_code

FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_2m` t
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products_2m` p ON t.id = p.parent_id
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_variants` v ON 
  REGEXP_EXTRACT(p.assortment, r'/variant/([a-f0-9-]+)') = v.id
ORDER BY t.moment DESC, t.id
LIMIT 5000
"""

rows = [dict(row) for row in client.query(query).result()]

# Группируем по task_id
tasks = {}
for row in rows:
    tid = row['id']
    if tid not in tasks:
        tasks[tid] = {
            'id': tid,
            'name': row['task_name'],
            'date': str(row['date']) if row['date'] else '',
            'productionStart': row['productionStart'],
            'productionEnd': row['productionEnd'],
            'products': []
        }
    if row['product_name']:
        tasks[tid]['products'].append({
            'name': row['product_name'],
            'code': row['product_code'],
            'quantity': float(row['planQuantity'] or 0)
        })

result['tasks'] = list(tasks.values())
print(f"    {len(result['tasks'])} заданий")

# 2. Этапы с материалами
print("  📦 Загрузка этапов с материалами...")
query = f"""
SELECT 
  c.id as stage_id,
  c.name as stage_name,
  DATE(TIMESTAMP(c.moment)) as date,
  c.productionVolume,
  c.labourUnitCost,
  SAFE_CAST(c.defect as STRING) as defect,
  
  -- Материалы
  m.id as material_line_id,
  m.consumedQuantity,
  v.name as material_name,
  v.code as material_code

FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m` c
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials_2m` m ON c.id = m.parent_id
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_variants` v ON 
  REGEXP_EXTRACT(m.assortment, r'/variant/([a-f0-9-]+)') = v.id
ORDER BY c.moment DESC, c.id
LIMIT 10000
"""

rows = [dict(row) for row in client.query(query).result()]

# Группируем по stage_id
stages = {}
for row in rows:
    sid = row['stage_id']
    if sid not in stages:
        stages[sid] = {
            'id': sid,
            'name': row['stage_name'],
            'date': str(row['date']) if row['date'] else '',
            'volume': float(row['productionVolume'] or 0),
            'labourCost': float(row['labourUnitCost'] or 0),
            'defect': row['defect'] == 'true',
            'materials': []
        }
    if row['material_name']:
        stages[sid]['materials'].append({
            'name': row['material_name'],
            'code': row['material_code'],
            'consumed': float(row['consumedQuantity'] or 0)
        })

result['stages'] = list(stages.values())
print(f"    {len(result['stages'])} этапов")

# 3. Топ материалов по расходу
print("  🏆 Топ материалов...")
query = f"""
SELECT 
  v.name as material_name,
  v.code as material_code,
  SUM(SAFE_CAST(m.consumedQuantity as FLOAT64)) as total_consumed,
  COUNT(*) as usage_count
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials_2m` m
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_variants` v ON 
  REGEXP_EXTRACT(m.assortment, r'/variant/([a-f0-9-]+)') = v.id
WHERE v.name IS NOT NULL
GROUP BY 1, 2
ORDER BY 3 DESC
LIMIT 30
"""
result['top_materials'] = [dict(row) for row in client.query(query).result()]
print(f"    {len(result['top_materials'])} материалов")

# Метаданные
result['meta'] = {
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'period': 'last_2_months'
}

# Сохраняем
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2, default=str)

print(f"\n✅ Данные сохранены в {OUTPUT_FILE}")
print(f"   Заданий: {len(result['tasks'])}, Этапов: {len(result['stages'])}")
