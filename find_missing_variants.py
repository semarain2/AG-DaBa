"""
Находит все недостающие варианты в variants.json и загружает их из МойСклад
"""
import json
from collections import defaultdict

# Загружаем данные
with open('production_data_full/stages_full.json', 'r', encoding='utf-8') as f:
    stages = json.load(f)

with open('production_data/variants.json', 'r', encoding='utf-8') as f:
    existing_variants = {v['id']: v['name'] for v in json.load(f)}

def get_id(href):
    if '/variant/' in href:
        return href.split('/variant/')[1].split('?')[0]
    if '/product/' in href:
        return href.split('/product/')[1].split('?')[0]
    return ''

def is_uuid(s):
    """Проверяет похоже ли на UUID"""
    if len(s) == 36 and s.count('-') == 4:
        return True
    return False

# Собираем все ID из stages
all_ids = set()
for stage in stages:
    for prod in stage.get("products_rows", []):
        pid = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if pid:
            all_ids.add(pid)
    for mat in stage.get("materials_rows", []):
        mid = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        if mid:
            all_ids.add(mid)

print(f"Всего уникальных ID в stages: {len(all_ids)}")
print(f"Есть в variants.json: {len(existing_variants)}")

# Находим недостающие
missing_ids = all_ids - set(existing_variants.keys())
print(f"Недостающих: {len(missing_ids)}")

if missing_ids:
    print(f"\nПримеры недостающих ID:")
    for mid in list(missing_ids)[:10]:
        print(f"  {mid}")
    
    # Сохраняем список для загрузки
    with open('missing_variant_ids.txt', 'w') as f:
        for mid in missing_ids:
            f.write(mid + '\n')
    print(f"\nСписок сохранён в missing_variant_ids.txt")
    print("Нужно загрузить их из МойСклад API")
