"""
Расход базового сырья на единицу финальной продукции
=====================================================
Агрегирует все этапы для каждого конечного продукта
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

print("📊 Расчёт сырья на финальную продукцию...")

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
        return variants.get(parts[1].split("?")[0], parts[1][:12] + "...")
    return None

def get_id(href):
    if not href:
        return None
    parts = href.split("/variant/")
    if len(parts) > 1:
        return parts[1].split("?")[0]
    return None

# Загружаем этапы
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

# Агрегируем по каждому продукту
# Ключ: product_id -> {materials: {mat_id: total_qty}, total_produced: X}
products_data = defaultdict(lambda: {"materials": defaultdict(float), "total_produced": 0, "total_labour": 0})

for stage in stages:
    products_qty = sum(p.get("producedQuantity", 0) for p in stage.get("products_rows", []))
    labour = stage.get("labourUnitCost", 0) * stage.get("productionVolume", 0)
    
    for p in stage.get("products_rows", []):
        prod_id = get_id(p.get("assortment", {}).get("meta", {}).get("href", ""))
        prod_qty = p.get("producedQuantity", 0)
        
        if prod_id and prod_qty > 0:
            products_data[prod_id]["total_produced"] += prod_qty
            products_data[prod_id]["total_labour"] += labour
            
            # Добавляем материалы
            for m in stage.get("materials_rows", []):
                mat_id = get_id(m.get("assortment", {}).get("meta", {}).get("href", ""))
                mat_qty = m.get("consumedQuantity", 0)
                if mat_id:
                    products_data[prod_id]["materials"][mat_id] += mat_qty

# Формируем результат
result = []

for prod_id, data in products_data.items():
    if data["total_produced"] > 0:
        materials_list = []
        for mat_id, total_qty in data["materials"].items():
            per_unit = total_qty / data["total_produced"]
            materials_list.append({
                "id": mat_id,
                "name": get_name(f"/variant/{mat_id}") or mat_id[:12],
                "total_qty": round(total_qty, 2),
                "per_unit": round(per_unit, 4)
            })
        
        # Сортируем материалы по количеству
        materials_list.sort(key=lambda x: -x["total_qty"])
        
        result.append({
            "id": prod_id,
            "name": get_name(f"/variant/{prod_id}") or prod_id[:12],
            "total_produced": data["total_produced"],
            "total_labour": round(data["total_labour"]),
            "labour_per_unit": round(data["total_labour"] / data["total_produced"], 2),
            "materials": materials_list,
            "materials_count": len(materials_list)
        })

# Сортируем по количеству произведённого
result.sort(key=lambda x: -x["total_produced"])

output = {
    "products": result[:100],  # Топ 100
    "summary": {
        "total_products": len(result),
        "total_produced": sum(p["total_produced"] for p in result),
        "total_labour": sum(p["total_labour"] for p in result)
    }
}

with open(OUTPUT_DIR / "bom.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ Готово")
print(f"   Продуктов: {len(result)}")
print(f"   Общий объём: {output['summary']['total_produced']}")
