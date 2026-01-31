"""
Загружает недостающие варианты из МойСклад API
"""
import json
import requests
import time

# ВВЕДИТЕ ТОКЕН:
TOKEN = input("Введите токен МойСклад: ").strip()

if not TOKEN:
    print("❌ Токен не введён!")
    exit(1)

headers = {
    'Authorization': f'Bearer {TOKEN}',
    'Content-Type': 'application/json'
}

# Загружаем существующие варианты
with open('production_data/variants.json', 'r', encoding='utf-8') as f:
    existing = json.load(f)
    existing_dict = {v['id']: v for v in existing}

# Загружаем недостающие ID
with open('missing_variant_ids.txt', 'r') as f:
    missing_ids = [line.strip() for line in f if line.strip()]

print(f"Недостающих ID: {len(missing_ids)}")
print("Загружаем из МойСклад...")

new_variants = []
errors = 0

for i, vid in enumerate(missing_ids):
    if i % 50 == 0:
        print(f"  Прогресс: {i}/{len(missing_ids)}...")
    
    # Пробуем как variant
    url = f'https://api.moysklad.ru/api/remap/1.2/entity/variant/{vid}'
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        new_variants.append({
            'id': vid,
            'name': data.get('name', vid),
            'code': data.get('code', '')
        })
    elif response.status_code == 404:
        # Пробуем как product
        url2 = f'https://api.moysklad.ru/api/remap/1.2/entity/product/{vid}'
        response2 = requests.get(url2, headers=headers)
        if response2.status_code == 200:
            data = response2.json()
            new_variants.append({
                'id': vid,
                'name': data.get('name', vid),
                'code': data.get('code', '')
            })
        else:
            errors += 1
    else:
        errors += 1
    
    # Небольшая пауза чтобы не перегрузить API
    if i % 100 == 99:
        time.sleep(0.5)

print(f"\nЗагружено новых: {len(new_variants)}")
print(f"Ошибок: {errors}")

# Добавляем к существующим
for v in new_variants:
    if v['id'] not in existing_dict:
        existing.append(v)

# Сохраняем
with open('production_data/variants.json', 'w', encoding='utf-8') as f:
    json.dump(existing, f, ensure_ascii=False, indent=2)

print(f"✅ Сохранено в variants.json")
print(f"   Всего вариантов: {len(existing)}")
