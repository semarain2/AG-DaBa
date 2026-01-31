"""
Построение BOM для каждого продукта
====================================
Разделяет: полные цепочки vs неполные
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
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

print(f"   {len(stages)} этапов")

# Индексы
product_to_stages = defaultdict(list)  # Продукт → этапы где производится
all_products = set()
all_materials = set()

for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if prod_id:
            product_to_stages[prod_id].append(stage)
            all_products.add(prod_id)
    
    for mat in stage.get("materials_rows", []):
        mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        if mat_id:
            all_materials.add(mat_id)

# Товары которые ТОЛЬКО используются (не производятся) = сырьё
raw_materials = all_materials - all_products

# Товары которые производятся
produced_items = all_products

print(f"   Производится: {len(produced_items)} товаров")
print(f"   Сырьё (не производится): {len(raw_materials)} товаров")

def build_bom(product_id, max_depth=10):
    """Строит BOM для продукта"""
    bom = {
        "product_id": product_id,
        "product_name": variants.get(product_id, product_id[:12]),
        "chain": [],
        "raw_materials": [],
        "incomplete_materials": [],  # Материалы без цепочки
        "depth": 0,
        "complete": True
    }
    
    to_trace = [(product_id, 0)]
    traced = set()
    
    while to_trace:
        item_id, depth = to_trace.pop(0)
        
        if item_id in traced or depth > max_depth:
            continue
        traced.add(item_id)
        bom["depth"] = max(bom["depth"], depth)
        
        item_name = variants.get(item_id, item_id[:12])
        
        # Ищем этапы производства
        prod_stages = product_to_stages.get(item_id, [])
        
        if not prod_stages:
            # Это конечная точка
            if item_id in raw_materials:
                # Настоящее сырьё
                bom["raw_materials"].append(item_name)
            else:
                # Производство не найдено в данных
                bom["incomplete_materials"].append(item_name)
                bom["complete"] = False
        else:
            # Есть производство
            stage = prod_stages[0]
            step = {
                "name": item_name,
                "stage": stage.get("name"),
                "date": stage.get("moment", "")[:10],
                "materials": []
            }
            
            for mat in stage.get("materials_rows", []):
                mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_name = get_name(mat.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_qty = mat.get("consumedQuantity", 0)
                step["materials"].append({"name": mat_name, "qty": mat_qty})
                
                if mat_id and mat_id not in traced:
                    to_trace.append((mat_id, depth + 1))
            
            bom["chain"].append(step)
    
    return bom

# Строим BOM для всех производимых товаров
print("\n🔨 Построение BOM...")
complete_boms = []
incomplete_boms = []

for i, prod_id in enumerate(produced_items):
    bom = build_bom(prod_id)
    if bom["complete"]:
        complete_boms.append(bom)
    else:
        incomplete_boms.append(bom)
    
    if (i + 1) % 50 == 0:
        print(f"   {i+1}/{len(produced_items)}")

print(f"\n✅ Готово:")
print(f"   Полные цепочки: {len(complete_boms)}")
print(f"   Неполные (нет истории): {len(incomplete_boms)}")

# Сортируем по глубине
complete_boms.sort(key=lambda x: -x["depth"])
incomplete_boms.sort(key=lambda x: -x["depth"])

output = {
    "complete": complete_boms,  # Все с полной цепочкой
    "incomplete": incomplete_boms,  # Все без полной цепочки
    "summary": {
        "total_products": len(produced_items),
        "complete_count": len(complete_boms),
        "incomplete_count": len(incomplete_boms),
        "raw_materials_count": len(raw_materials)
    }
}

with open(OUTPUT_DIR / "product_bom.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n💾 Сохранено в product_bom.json")
