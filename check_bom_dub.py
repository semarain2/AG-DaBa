"""
Проверка BOM для Дуб Эдисон 904 - ищем материалы через всю цепочку
"""
import json
from collections import defaultdict

# Загружаем данные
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

# Строим индекс производственных этапов
product_to_stages = defaultdict(list)
for stage in stages:
    for prod in stage.get('products_rows', []):
        prod_id = get_id(prod.get('assortment', {}).get('meta', {}).get('href', ''))
        if prod_id:
            product_to_stages[prod_id].append(stage)

print("="*60)
print("1. Все этапы для Полотно 502/4 Дуб 800")
print("="*60)

# Находим конечный продукт
target_name = "Полотно 502/4 (Дуб Эдисон серый(904), 800"
target_id = None
for vid, vname in variants.items():
    if target_name in vname and 'ФП' in vname:
        target_id = vid
        print(f"Целевой продукт: {vname}")
        break

if target_id:
    stages_for_target = product_to_stages.get(target_id, [])
    print(f"Найдено этапов: {len(stages_for_target)}")
    
    if stages_for_target:
        stage = stages_for_target[0]
        print(f"\nПервый этап:")
        print(f"  Дата: {stage.get('moment', '')[:10]}")
        
        print(f"\n  Материалы ({len(stage.get('materials_rows', []))}):")
        for mat in stage.get('materials_rows', []):
            mat_id = get_id(mat.get('assortment', {}).get('meta', {}).get('href', ''))
            mat_name = variants.get(mat_id, mat_id[:20])
            qty = mat.get('consumedQuantity', 0)
            print(f"    {mat_name[:50]}: {qty}")

print()
print("="*60)
print("2. Ищем этапы где используется пленка ФП Дуб 904")  
print("="*60)

film_usage = []
for stage in stages:
    for mat in stage.get('materials_rows', []):
        mat_id = get_id(mat.get('assortment', {}).get('meta', {}).get('href', ''))
        mat_name = variants.get(mat_id, '')
        if '904' in mat_name and ('Плен' in mat_name or 'плен' in mat_name):
            qty = mat.get('consumedQuantity', 0)
            products = [variants.get(get_id(p.get('assortment', {}).get('meta', {}).get('href', '')), '')[:40] 
                       for p in stage.get('products_rows', [])]
            film_usage.append({
                'film': mat_name[:60],
                'qty': qty,
                'products': products,
                'date': stage.get('moment', '')[:10]
            })

print(f"Найдено этапов с пленкой 904: {len(film_usage)}")
for fu in film_usage[:5]:
    print(f"\n  Пленка: {fu['film']}")
    print(f"  Расход: {fu['qty']}")
    print(f"  Дата: {fu['date']}")
    print(f"  Продукты: {fu['products'][:3]}")
