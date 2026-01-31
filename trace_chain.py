"""
Трассировка производственной цепочки до исходного сырья
========================================================
Ищет из чего изначально собран продукт
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

# Справочник
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants = {v["id"]: v["name"] for v in json.load(f)}
except:
    variants = {}

def get_name(href):
    if not href:
        return None
    parts = href.split("/variant/")
    if len(parts) > 1:
        vid = parts[1].split("?")[0]
        return variants.get(vid, vid[:12])
    return None

def get_id(href):
    if not href:
        return None
    parts = href.split("/variant/")
    if len(parts) > 1:
        return parts[1].split("?")[0]
    return None

# Загружаем этапы
print("📂 Загрузка данных...")
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

# Строим индекс: продукт → [этапы где он производится]
# и индекс: материал ← [этапы где он используется]
product_to_stages = defaultdict(list)  # Продукт создаётся в этих этапах
material_to_stages = defaultdict(list)  # Материал используется в этих этапах

for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if prod_id:
            product_to_stages[prod_id].append(stage)
    
    for mat in stage.get("materials_rows", []):
        mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        if mat_id:
            material_to_stages[mat_id].append(stage)

def trace_back(product_name_part, max_depth=10):
    """Трассирует назад от продукта до исходного сырья"""
    print(f"\n🔍 Поиск: {product_name_part}")
    print("=" * 70)
    
    # Находим продукт
    found_id = None
    found_name = None
    for vid, vname in variants.items():
        if product_name_part in vname:
            found_id = vid
            found_name = vname
            break
    
    if not found_id:
        print("❌ Продукт не найден")
        return
    
    print(f"📦 Продукт: {found_name}")
    
    # Трассируем назад
    to_trace = [(found_id, found_name, 0)]
    traced = set()
    raw_materials = []
    
    while to_trace:
        item_id, item_name, depth = to_trace.pop(0)
        
        if item_id in traced or depth > max_depth:
            continue
        traced.add(item_id)
        
        indent = "   " * depth
        
        # Ищем этапы где этот продукт производится (чтобы найти его материалы)
        production_stages = product_to_stages.get(item_id, [])
        
        if not production_stages:
            # Это сырьё - не производится, только используется
            raw_materials.append(item_name)
            print(f"{indent}🌱 СЫРЬЁ: {item_name}")
        else:
            # Нашли этап производства
            stage = production_stages[0]  # Берём первый пример
            print(f"{indent}⚙️ {item_name}")
            print(f"{indent}   └─ Этап: {stage.get('name', '?')}")
            
            # Материалы этого этапа
            for mat in stage.get("materials_rows", []):
                mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_name = get_name(mat.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_qty = mat.get("consumedQuantity", 0)
                
                if mat_id and mat_id not in traced:
                    to_trace.append((mat_id, mat_name, depth + 1))
    
    print("\n" + "=" * 70)
    print("🌱 Исходное сырьё:")
    for rm in set(raw_materials):
        print(f"   • {rm}")

# Трассируем коробки
trace_back("69,5х24")
print("\n\n")
trace_back("69,5х26")
