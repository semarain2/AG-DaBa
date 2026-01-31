"""
Генерация данных для дашборда расхода сырья на единицу продукции
================================================================
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

print("📊 Обработка данных для дашборда...")

# Загружаем справочник variant
print("  📚 Загрузка справочника...")
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants_list = json.load(f)
    variants = {v["id"]: v["name"] for v in variants_list}
    print(f"    {len(variants)} названий загружено")
except:
    variants = {}
    print("    ⚠ Справочник не найден")

def get_variant_name(href):
    """Извлекает название из href variant"""
    if not href:
        return None
    # Извлекаем ID из href
    parts = href.split("/variant/")
    if len(parts) > 1:
        vid = parts[1].split("?")[0]
        return variants.get(vid, vid[:8] + "...")
    return None

# Загружаем этапы
print("  📦 Загрузка этапов...")
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)
print(f"    {len(stages)} этапов")

# Обрабатываем каждый этап
batches = []

for stage in stages:
    batch = {
        "id": stage["id"],
        "name": stage.get("name", "—"),
        "date": stage.get("moment", "")[:16] if stage.get("moment") else "",
        "volume": stage.get("productionVolume", 0),
        "labourCost": stage.get("labourUnitCost", 0),
        "defect": stage.get("defect", False),
        "employee": None,
        "materials": [],
        "products": [],
        "materials_per_unit": []
    }
    
    # Извлекаем сотрудника из attributes
    for attr in stage.get("attributes", []):
        if attr.get("name") == "[Сотрудник]":
            batch["employee"] = attr.get("value", {}).get("name")
    
    # Materials (вход)
    materials_rows = stage.get("materials_rows", [])
    for m in materials_rows:
        href = m.get("assortment", {}).get("meta", {}).get("href", "")
        batch["materials"].append({
            "name": get_variant_name(href) or "Материал",
            "quantity": m.get("consumedQuantity", 0)
        })
    
    # Products (выход)
    products_rows = stage.get("products_rows", [])
    for p in products_rows:
        href = p.get("assortment", {}).get("meta", {}).get("href", "")
        batch["products"].append({
            "name": get_variant_name(href) or "Продукт",
            "quantity": p.get("producedQuantity", 0)
        })
    
    # Расчет: сколько материала на 1 единицу продукции
    total_produced = sum(p["quantity"] for p in batch["products"]) or 1
    for m in batch["materials"]:
        batch["materials_per_unit"].append({
            "material": m["name"],
            "per_unit": round(m["quantity"] / total_produced, 4),
            "total": m["quantity"]
        })
    
    batches.append(batch)

# Сортируем по дате (новые сверху)
batches.sort(key=lambda x: x["date"], reverse=True)

# Сохраняем
output = {
    "batches": batches,
    "summary": {
        "total_batches": len(batches),
        "total_volume": sum(b["volume"] for b in batches),
        "total_labour": sum(b["labourCost"] * b["volume"] for b in batches),
        "defects": sum(1 for b in batches if b["defect"])
    }
}

with open(OUTPUT_DIR / "batch_costs.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ Сохранено в batch_costs.json")
print(f"   Партий: {len(batches)}")
print(f"   Объём: {output['summary']['total_volume']}")
