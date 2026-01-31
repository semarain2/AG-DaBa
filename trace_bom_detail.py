"""
Анализ цепочки BOM для наличника с выводом единиц измерения
"""
import json
from collections import defaultdict

DATA_DIR = "production_data_full"
VARIANTS_FILE = "production_data/variants.json"

# Загрузка данных
with open(f'{DATA_DIR}/stages_full.json', 'r', encoding='utf-8') as f:
    stages = json.load(f)

with open(VARIANTS_FILE, 'r', encoding='utf-8') as f:
    variants = {v['id']: v['name'] for v in json.load(f)}

def get_id(href):
    if not href:
        return None
    parts = href.split('/variant/')
    if len(parts) > 1:
        return parts[1].split('?')[0]
    return None

# Индекс: product_id -> stages где он производится
product_to_stages = defaultdict(list)
for stage in stages:
    for prod in stage.get('products_rows', []):
        prod_id = get_id(prod.get('assortment', {}).get('meta', {}).get('href', ''))
        if prod_id:
            product_to_stages[prod_id].append(stage)

def trace_bom_chain(product_name_pattern, depth=0, max_depth=10, visited=None):
    """Трассировка цепочки BOM с выводом всех коэффициентов"""
    if visited is None:
        visited = set()
    
    indent = "  " * depth
    
    # Найти product_id по имени
    product_id = None
    product_name = None
    for vid, vname in variants.items():
        if product_name_pattern in vname:
            product_id = vid
            product_name = vname
            break
    
    if not product_id:
        print(f"{indent}❌ Не найдено: {product_name_pattern}")
        return {}
    
    if product_id in visited:
        print(f"{indent}⚠️ Цикл: {product_name[:50]}")
        return {}
    
    visited.add(product_id)
    
    # Найти этапы производства
    prod_stages = product_to_stages.get(product_id, [])
    
    if not prod_stages:
        print(f"{indent}🌿 СЫРЬЁ: {product_name}")
        return {product_name: 1.0}
    
    print(f"{indent}📦 {product_name[:70]}")
    
    # Собираем материалы
    all_materials = defaultdict(list)
    
    for stage in prod_stages[:3]:  # Берём первые 3 этапа для примера
        prod_qty = 0
        for prod in stage.get('products_rows', []):
            pid = get_id(prod.get('assortment', {}).get('meta', {}).get('href', ''))
            if pid == product_id:
                prod_qty = prod.get('producedQuantity', 0)
                break
        
        if prod_qty <= 0:
            continue
        
        for mat in stage.get('materials_rows', []):
            mat_id = get_id(mat.get('assortment', {}).get('meta', {}).get('href', ''))
            mat_qty = mat.get('consumedQuantity', 0)
            mat_name = variants.get(mat_id, 'N/A')
            
            if mat_id and mat_qty > 0:
                ratio = mat_qty / prod_qty
                all_materials[mat_id].append({
                    'name': mat_name,
                    'ratio': ratio,
                    'mat_qty': mat_qty,
                    'prod_qty': prod_qty
                })
    
    # Выводим материалы и рекурсивно их обрабатываем
    bom = defaultdict(float)
    
    for mat_id, mat_list in all_materials.items():
        avg_ratio = sum(m['ratio'] for m in mat_list) / len(mat_list)
        mat_name = mat_list[0]['name']
        mat_qty = mat_list[0]['mat_qty']
        prod_qty = mat_list[0]['prod_qty']
        
        print(f"{indent}  └─ {mat_name[:60]}")
        print(f"{indent}     Расход: {mat_qty:.2f} / {prod_qty:.2f} = {avg_ratio:.4f}")
        
        if depth < max_depth:
            # Рекурсивно обрабатываем материал
            sub_bom = trace_bom_chain(mat_name[:30], depth + 1, max_depth, visited.copy())
            for raw_name, raw_ratio in sub_bom.items():
                bom[raw_name] += avg_ratio * raw_ratio
                print(f"{indent}     → {raw_name[:40]}: {avg_ratio:.4f} × {raw_ratio:.4f} = {avg_ratio * raw_ratio:.4f}")
    
    return dict(bom)

# Трассируем наличник
print("=" * 80)
print("ТРАССИРОВКА BOM: Наличник 68х5,5 Белый")
print("=" * 80)

bom = trace_bom_chain("Наличник 68х5,5х2150 (Белый(710))", max_depth=7)

print("\n" + "=" * 80)
print("ИТОГО СЫРЬЁ НА 1 НАЛИЧНИК:")
print("=" * 80)
for name, qty in sorted(bom.items()):
    print(f"  {name[:60]}: {qty:.4f}")
