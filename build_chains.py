"""
Построение цепочек производства
================================
Связывает этапы где выход одного = вход другого
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

print("🔗 Построение производственных цепочек...")

# Загружаем справочник
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants_list = json.load(f)
    variants = {v["id"]: v["name"] for v in variants_list}
except:
    variants = {}

def extract_variant_id(href):
    if not href:
        return None
    parts = href.split("/variant/")
    if len(parts) > 1:
        return parts[1].split("?")[0]
    return None

def get_name(vid):
    return variants.get(vid, vid[:12] + "..." if vid else "—")

# Загружаем этапы
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)
print(f"  {len(stages)} этапов загружено")

# Индексируем этапы по входному материалу
# Ключ: variant_id материала -> список этапов где он используется
stages_by_input = defaultdict(list)
# Ключ: variant_id продукта -> этап который его производит
stages_by_output = defaultdict(list)

for stage in stages:
    stage_info = {
        "id": stage["id"],
        "name": stage.get("name", "—"),
        "date": stage.get("moment", "")[:16],
        "volume": stage.get("productionVolume", 0),
        "labourCost": stage.get("labourUnitCost", 0) * stage.get("productionVolume", 0),
        "labourPerUnit": stage.get("labourUnitCost", 0),
        "materials": [],
        "products": [],
        "employee": None
    }
    
    # Сотрудник
    for attr in stage.get("attributes", []):
        if attr.get("name") == "[Сотрудник]":
            stage_info["employee"] = attr.get("value", {}).get("name")
    
    # Материалы (вход)
    for m in stage.get("materials_rows", []):
        vid = extract_variant_id(m.get("assortment", {}).get("meta", {}).get("href"))
        if vid:
            stage_info["materials"].append({
                "id": vid,
                "name": get_name(vid),
                "qty": m.get("consumedQuantity", 0)
            })
            stages_by_input[vid].append(stage_info)
    
    # Продукты (выход)
    for p in stage.get("products_rows", []):
        vid = extract_variant_id(p.get("assortment", {}).get("meta", {}).get("href"))
        if vid:
            stage_info["products"].append({
                "id": vid,
                "name": get_name(vid),
                "qty": p.get("producedQuantity", 0)
            })
            stages_by_output[vid].append(stage_info)

# Строим цепочки
# Цепочка: последовательность этапов где выход одного = вход другого
print("  Построение цепочек...")

chains = []
visited = set()

def build_chain(start_stage, product_id):
    """Рекурсивно строит цепочку от продукта"""
    chain = [start_stage]
    current_product = product_id
    
    # Ищем этапы которые используют этот продукт как материал
    next_stages = stages_by_input.get(current_product, [])
    
    for next_stage in next_stages:
        if next_stage["id"] not in visited:
            visited.add(next_stage["id"])
            # Проверяем есть ли у этого этапа выходной продукт
            for prod in next_stage["products"]:
                sub_chain = build_chain(next_stage, prod["id"])
                if sub_chain:
                    chain.extend(sub_chain)
                    break
    
    return chain

# Находим начальные этапы (те, чьи материалы не производятся другими этапами)
all_produced = set(stages_by_output.keys())

for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = extract_variant_id(prod.get("assortment", {}).get("meta", {}).get("href"))
        if prod_id and stage["id"] not in visited:
            # Это потенциальное начало цепочки
            visited.add(stage["id"])
            
            stage_info = None
            for s in stages_by_output.get(prod_id, []):
                if s["id"] == stage["id"]:
                    stage_info = s
                    break
            
            if stage_info:
                chain = build_chain(stage_info, prod_id)
                if len(chain) >= 1:
                    chains.append(chain)

# Формируем результат
result_chains = []
for chain in chains:
    if len(chain) >= 1:
        total_labour = sum(s["labourCost"] for s in chain)
        
        # Первый вход и последний выход
        first_materials = chain[0]["materials"] if chain else []
        last_products = chain[-1]["products"] if chain else []
        
        result_chains.append({
            "stages": [{
                "name": s["name"],
                "date": s["date"],
                "volume": s["volume"],
                "labour": s["labourCost"],
                "employee": s["employee"],
                "in": [m["name"] + f" ({m['qty']})" for m in s["materials"]],
                "out": [p["name"] + f" ({p['qty']})" for p in s["products"]]
            } for s in chain],
            "total_stages": len(chain),
            "total_labour": total_labour,
            "start_material": first_materials[0]["name"] if first_materials else "—",
            "end_product": last_products[0]["name"] if last_products else "—"
        })

# Сортируем по количеству этапов (длинные цепочки сверху)
result_chains.sort(key=lambda x: -x["total_stages"])

output = {
    "chains": result_chains[:200],  # Топ 200
    "summary": {
        "total_chains": len(result_chains),
        "multi_stage": sum(1 for c in result_chains if c["total_stages"] > 1),
        "total_labour": sum(c["total_labour"] for c in result_chains)
    }
}

with open(OUTPUT_DIR / "chains.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ Сохранено {len(result_chains)} цепочек")
print(f"   Многоэтапных: {output['summary']['multi_stage']}")
