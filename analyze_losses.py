"""
Анализ брака и потерь в производстве
===================================
"""
import json
from pathlib import Path

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

print("🔍 Анализ брака и потерь...")

# Справочник
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants_list = json.load(f)
    variants = {v["id"]: v["name"] for v in variants_list}
except:
    variants = {}

def get_name(href):
    if not href:
        return None
    parts = href.split("/variant/")
    if len(parts) > 1:
        vid = parts[1].split("?")[0]
        return variants.get(vid, vid[:12] + "...")
    return None

# Загружаем этапы
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

# Анализируем
defects = []       # Этапы с браком
losses = []        # Этапы где потери (вход > выход)
surplus = []       # Этапы где излишки (выход > вход)

for stage in stages:
    materials_qty = sum(
        m.get("consumedQuantity", 0) 
        for m in stage.get("materials_rows", [])
    )
    products_qty = sum(
        p.get("producedQuantity", 0) 
        for p in stage.get("products_rows", [])
    )
    
    diff = products_qty - materials_qty
    
    # Получаем названия
    mat_names = []
    for m in stage.get("materials_rows", []):
        href = m.get("assortment", {}).get("meta", {}).get("href", "")
        name = get_name(href)
        if name:
            mat_names.append(f"{name} ({m.get('consumedQuantity', 0)})")
    
    prod_names = []
    for p in stage.get("products_rows", []):
        href = p.get("assortment", {}).get("meta", {}).get("href", "")
        name = get_name(href)
        if name:
            prod_names.append(f"{name} ({p.get('producedQuantity', 0)})")
    
    item = {
        "name": stage.get("name", "—"),
        "date": stage.get("moment", "")[:16],
        "materials": mat_names,
        "products": prod_names,
        "materials_qty": materials_qty,
        "products_qty": products_qty,
        "diff": diff,
        "labour": stage.get("labourUnitCost", 0) * stage.get("productionVolume", 0)
    }
    
    # Брак
    if stage.get("defect"):
        item["type"] = "defect"
        defects.append(item)
    # Потери (израсходовали больше чем произвели)
    elif materials_qty > products_qty and materials_qty > 0:
        item["type"] = "loss"
        item["loss_pct"] = round((1 - products_qty / materials_qty) * 100, 1) if materials_qty else 0
        losses.append(item)
    # Излишки (произвели больше чем израсходовали)
    elif products_qty > materials_qty and materials_qty > 0:
        item["type"] = "surplus"
        item["surplus_pct"] = round((products_qty / materials_qty - 1) * 100, 1) if materials_qty else 0
        surplus.append(item)

# Сортируем
losses.sort(key=lambda x: x["diff"])
surplus.sort(key=lambda x: -x["diff"])

output = {
    "defects": defects,
    "losses": losses[:50],  # Топ 50 потерь
    "surplus": surplus[:50],  # Топ 50 излишков
    "summary": {
        "total_defects": len(defects),
        "total_with_losses": len(losses),
        "total_with_surplus": len(surplus),
        "total_loss_qty": sum(abs(l["diff"]) for l in losses),
        "total_surplus_qty": sum(s["diff"] for s in surplus),
        "defect_labour_lost": sum(d["labour"] for d in defects)
    }
}

with open(OUTPUT_DIR / "losses.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ Анализ завершён")
print(f"   Брак: {len(defects)} этапов")
print(f"   Потери (вход > выход): {len(losses)} этапов, {output['summary']['total_loss_qty']:.0f} ед.")
print(f"   Излишки (выход > вход): {len(surplus)} этапов")
