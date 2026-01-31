"""
Анализ эффективности: сравнение по типу преобразования
=======================================================
Группирует по комбинации материал→продукт
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

print("📊 Анализ эффективности (по типу преобразования)...")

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

# Загружаем этапы
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

# Группируем по типу преобразования (материал → продукт)
transformations = defaultdict(list)

for stage in stages:
    materials_qty = sum(m.get("consumedQuantity", 0) for m in stage.get("materials_rows", []))
    products_qty = sum(p.get("producedQuantity", 0) for p in stage.get("products_rows", []))
    
    if products_qty > 0 and materials_qty > 0:
        ratio = materials_qty / products_qty
        
        # Детализация материалов
        mat_details = []
        for m in stage.get("materials_rows", []):
            href = m.get("assortment", {}).get("meta", {}).get("href", "")
            name = get_name(href)
            qty = m.get("consumedQuantity", 0)
            per_unit = qty / products_qty
            if name:
                mat_details.append({"name": name, "qty": qty, "per_unit": round(per_unit, 4)})
        
        prod_details = []
        for p in stage.get("products_rows", []):
            href = p.get("assortment", {}).get("meta", {}).get("href", "")
            name = get_name(href)
            qty = p.get("producedQuantity", 0)
            if name:
                prod_details.append({"name": name, "qty": qty})
        
        # Ключ группировки: первый материал → первый продукт (короткий - объединяет размеры)
        mat_key = mat_details[0]["name"] if mat_details else "?"
        prod_key = prod_details[0]["name"] if prod_details else "?"
        transform_key = f"{mat_key[:30]} → {prod_key[:30]}"
        
        transformations[transform_key].append({
            "name": stage.get("name", "—"),
            "date": stage.get("moment", "")[:16],
            "materials": mat_details,
            "products": prod_details,
            "materials_qty": materials_qty,
            "products_qty": products_qty,
            "ratio": ratio,
            "labour": stage.get("labourUnitCost", 0),
            "defect": stage.get("defect", False)
        })

# Для каждой группы считаем среднее и отклонения
result = []

for transform_key, items in transformations.items():
    if len(items) < 1:
        continue
    
    ratios = [i["ratio"] for i in items]
    avg_ratio = sum(ratios) / len(ratios) if ratios else 0
    
    for item in items:
        deviation = ((item["ratio"] / avg_ratio) - 1) * 100 if avg_ratio > 0 else 0
        item["avg_ratio"] = avg_ratio
        item["deviation"] = round(deviation, 1)
        item["transform_key"] = transform_key
        item["sample_count"] = len(items)  # Сколько примеров для сравнения
        
        # Для каждого материала добавляем среднее на 1 шт по этому типу
        for mat in item["materials"]:
            # Ищем средний per_unit для этого материала в этом типе
            all_per_units = []
            for other in items:
                for other_mat in other["materials"]:
                    if other_mat["name"] == mat["name"]:
                        all_per_units.append(other_mat["per_unit"])
            if all_per_units:
                mat["avg_per_unit"] = round(sum(all_per_units) / len(all_per_units), 4)
                mat["deviation"] = round(((mat["per_unit"] / mat["avg_per_unit"]) - 1) * 100, 1) if mat["avg_per_unit"] > 0 else 0
    
    result.extend(items)

# Сортируем по максимальному отклонению материала
def max_mat_deviation(item):
    devs = [abs(m.get("deviation", 0)) for m in item.get("materials", [])]
    return max(devs) if devs else 0

result.sort(key=lambda x: -max_mat_deviation(x))

# Выделяем проблемные ПО ОТКЛОНЕНИЮ МАТЕРИАЛОВ
def has_overuse_material(item):
    return any(m.get("deviation", 0) > 10 for m in item.get("materials", []))

def has_underuse_material(item):
    return any(m.get("deviation", 0) < -10 for m in item.get("materials", []))

overuse = [r for r in result if has_overuse_material(r) and r.get("sample_count", 1) > 1]
underuse = [r for r in result if has_underuse_material(r) and not has_overuse_material(r) and r.get("sample_count", 1) > 1]
normal = [r for r in result if not has_overuse_material(r) and not has_underuse_material(r) or r.get("sample_count", 1) <= 1]

output = {
    "overuse": overuse[:50],
    "underuse": underuse[:50],
    "normal": normal[:50],
    "summary": {
        "total_analyzed": len(result),
        "overuse_count": len(overuse),
        "underuse_count": len(underuse),
        "unique_transforms": len(transformations)
    }
}

with open(OUTPUT_DIR / "efficiency.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ Анализ завершён")
print(f"   Этапов: {len(result)}")
print(f"   Типов преобразований: {len(transformations)}")
print(f"   Перерасход: {len(overuse)}")
print(f"   Экономия: {len(underuse)}")
