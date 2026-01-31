"""
Анализ связи между заданиями и этапами через номера в названиях
===============================================================
"""
import json
import re
from pathlib import Path
from collections import defaultdict
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

print("📊 Анализ связи через названия...")

creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
client = bigquery.Client(project=PROJECT_ID, credentials=creds)

# Получаем задания и этапы
print("  📋 Загрузка заданий...")
tasks_query = f"""
SELECT id, name, moment, productionStart, productionEnd
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_2m`
ORDER BY moment DESC
LIMIT 100
"""
tasks = [dict(row) for row in client.query(tasks_query).result()]

print("  ⚙️ Загрузка этапов...")
stages_query = f"""
SELECT id, name, moment, productionVolume, labourUnitCost
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_2m`
ORDER BY moment DESC
LIMIT 500
"""
stages = [dict(row) for row in client.query(stages_query).result()]

# Анализируем названия
print("\n📝 Примеры названий заданий:")
for t in tasks[:5]:
    print(f"  {t['name'][:80]}...")

print("\n📝 Примеры названий этапов:")
for s in stages[:5]:
    print(f"  {s['name'][:80]}...")

# Ищем общие паттерны (номера)
def extract_numbers(text):
    if not text:
        return set()
    # Ищем 4+ значные числа (номера партий)
    return set(re.findall(r'\b\d{4,}\b', text))

# Пробуем связать
print("\n🔗 Попытка связи по номерам:")
matched = 0
for t in tasks[:20]:
    t_nums = extract_numbers(t['name'])
    if not t_nums:
        continue
    
    related_stages = []
    for s in stages:
        s_nums = extract_numbers(s['name'])
        if t_nums & s_nums:  # Пересечение
            related_stages.append(s['name'][:50])
    
    if related_stages:
        matched += 1
        print(f"\n  Задание: {t['name'][:60]}")
        print(f"  Номера: {t_nums}")
        print(f"  Связанные этапы ({len(related_stages)}):")
        for rs in related_stages[:3]:
            print(f"    - {rs}")

print(f"\n✅ Найдено связей: {matched} из 20 заданий")
