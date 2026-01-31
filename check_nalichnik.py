"""
Проверка расхода материалов на Наличник 68х5,5 Белый
"""
import json

# Загрузка данных
with open('production_data_full/stages_full.json', 'r', encoding='utf-8') as f:
    stages = json.load(f)

with open('production_data/variants.json', 'r', encoding='utf-8') as f:
    variants = {v['id']: v['name'] for v in json.load(f)}

def get_id(href):
    if not href:
        return None
    parts = href.split('/variant/')
    if len(parts) > 1:
        return parts[1].split('?')[0]
    return None

# Ищем этапы производства Наличника
print("=== Поиск этапов производства Наличника 68х5,5 Белый ===\n")

found_stages = []
for stage in stages:
    for prod in stage.get('products_rows', []):
        prod_id = get_id(prod.get('assortment', {}).get('meta', {}).get('href', ''))
        prod_name = variants.get(prod_id, '')
        
        if 'Наличник 68х5,5' in prod_name and 'Белый(710)' in prod_name:
            prod_qty = prod.get('producedQuantity', 0)
            
            print(f"Продукт: {prod_name}")
            print(f"Произведено: {prod_qty} шт")
            print("Материалы:")
            
            for mat in stage.get('materials_rows', []):
                mat_id = get_id(mat.get('assortment', {}).get('meta', {}).get('href', ''))
                mat_name = variants.get(mat_id, mat_id[:12] if mat_id else 'N/A')
                mat_qty = mat.get('consumedQuantity', 0)
                
                if prod_qty > 0:
                    ratio = mat_qty / prod_qty
                    print(f"  - {mat_name[:70]}")
                    print(f"    Расход: {mat_qty} / {prod_qty} = {ratio:.4f} на 1 шт")
            
            print("-" * 80)
            found_stages.append(stage)
            
            if len(found_stages) >= 5:
                break
    
    if len(found_stages) >= 5:
        break

print(f"\nВсего найдено {len(found_stages)} этапов")
