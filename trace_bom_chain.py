"""
Диагностика цепочки BOM для Полотно 502/4 Дуб 800
"""
import json
from collections import defaultdict

with open('production_data_full/stages_full.json', 'r', encoding='utf-8') as f:
    stages = json.load(f)

with open('production_data/variants.json', 'r', encoding='utf-8') as f:
    variants = {v['id']: v['name'] for v in json.load(f)}

def get_id(href):
    if '/variant/' in href:
        return href.split('/variant/')[1].split('?')[0]
    if '/product/' in href:
        return href.split('/product/')[1].split('?')[0]
    return ''

# Строим индекс
product_to_stages = defaultdict(list)
for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if prod_id:
            product_to_stages[prod_id].append(stage)

# Находим Полотно 502/4 Дуб 800
target_id = None
for vid, vname in variants.items():
    if '502/4' in vname and '904' in vname and '800' in vname and 'ФП' in vname:
        if 'Полотно 502/4 (Дуб' in vname:
            target_id = vid
            print(f"Целевой продукт: {vname}")
            print(f"ID: {vid}")
            break

if not target_id:
    print("Не найден!")
    exit()

def trace_chain(product_id, depth=0, visited=None):
    if visited is None:
        visited = set()
    if product_id in visited or depth > 10:
        return
    visited.add(product_id)
    
    indent = "  " * depth
    prod_name = variants.get(product_id, product_id[:30])
    print(f"{indent}📦 {prod_name[:50]}")
    
    prod_stages = product_to_stages.get(product_id, [])
    print(f"{indent}   Этапов: {len(prod_stages)}")
    
    if not prod_stages:
        print(f"{indent}   ⚠️ НЕТ ЭТАПОВ - это сырьё")
        return
    
    # Ищем производственный этап
    for s in prod_stages:
        materials = s.get("materials_rows", [])
        if not materials:
            continue
        
        mat_ids = set()
        for mat in materials:
            mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
            if mat_id:
                mat_ids.add(mat_id)
        
        if product_id not in mat_ids:  # Это производство, не перемещение
            print(f"{indent}   📋 Производственный этап от {s.get('moment', '')[:10]}")
            print(f"{indent}   Материалов: {len(materials)}")
            
            for mat in materials[:5]:
                mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_name = variants.get(mat_id, mat_id[:30])
                mat_qty = mat.get("consumedQuantity", 0)
                print(f"{indent}       → {mat_name[:45]}: {mat_qty}")
                
                # Рекурсия
                trace_chain(mat_id, depth + 1, visited.copy())
            break

print("\n" + "="*60)
print("ЦЕПОЧКА BOM:")
print("="*60)
trace_chain(target_id)
