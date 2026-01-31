"""
Экспорт BOM в Excel с количеством сырья на 1 единицу
====================================================
"""
import json
from pathlib import Path
import csv
from collections import defaultdict

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

# Модели для экспорта
MODELS = [
    "Полотно 103 ПЭТ (ПЭТ, стекло",
    "Полотно 103 ПЭТ (ПЭТ, глухое",
    "Полотно 103 Эмаль (Эмаль, стекло",
    "Полотно 103 Эмаль (Эмаль, глухое",
    "Полотно 502/4 (Белый(710)",
    "Полотно 502/4 (Лиственница Белая(701)",
    "Полотно 508/4 (Лиственница Белая(701)",
    "Полотно 502/4 (Дуб Эдисон серый(904)",
    "Полотно 508/4 (Дуб Эдисон серый(904)",
    "Полотно 538/4 (Белый Стипл(601)",
    "Полотно 355/1 (Белый(710)",
    "Полотно 355/2 (Белый(710)",
    "Полотно 323/1 (Белый(710)",
    "Полотно 323/2 (Белый(710)",
    "Полотно 325/1 (Лиственница Белая(701)",
    "Полотно 325/2 (Лиственница Белая(701)",
    "Полотно 320/2 (Белый(710)",
    "Полотно 382/1 (Белый(710)",
]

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

# Строим индексы
product_to_stages = defaultdict(list)
for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if prod_id:
            product_to_stages[prod_id].append(stage)

def calculate_bom_quantities(product_id, visited=None):
    """Рассчитывает количество каждого материала на 1 единицу продукта"""
    if visited is None:
        visited = set()
    
    if product_id in visited:
        return {}
    visited.add(product_id)
    
    bom = defaultdict(float)
    
    # Находим этапы где производится этот продукт
    prod_stages = product_to_stages.get(product_id, [])
    
    if not prod_stages:
        # Это сырьё
        name = variants.get(product_id, product_id[:12])
        return {name: 1.0}
    
    # Берём среднее по всем этапам
    all_ratios = defaultdict(list)
    
    for stage in prod_stages:
        # Находим сколько этого продукта произведено
        prod_qty = 0
        for prod in stage.get("products_rows", []):
            pid = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
            if pid == product_id:
                prod_qty = prod.get("producedQuantity", 0)
                break
        
        if prod_qty <= 0:
            continue
        
        # Материалы на единицу
        for mat in stage.get("materials_rows", []):
            mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
            mat_qty = mat.get("consumedQuantity", 0)
            
            if mat_id and mat_qty > 0:
                ratio = mat_qty / prod_qty
                all_ratios[mat_id].append(ratio)
    
    # Среднее по каждому материалу
    for mat_id, ratios in all_ratios.items():
        avg_ratio = sum(ratios) / len(ratios)
        
        # Рекурсивно раскрываем материал
        sub_bom = calculate_bom_quantities(mat_id, visited.copy())
        
        for raw_name, raw_ratio in sub_bom.items():
            bom[raw_name] += avg_ratio * raw_ratio
    
    return dict(bom)

# Ищем модели и рассчитываем BOM
print("\n🔍 Поиск моделей и расчёт BOM...")
found_models = []

for model_search in MODELS:
    # Ищем модель размера 800
    for vid, vname in variants.items():
        if model_search in vname and "800" in vname:
            print(f"   ✅ {vname}")
            bom = calculate_bom_quantities(vid)
            found_models.append({
                "model": vname,
                "bom": bom
            })
            break
    else:
        # Ищем без размера
        for vid, vname in variants.items():
            if model_search in vname:
                print(f"   ⚠️ {vname} (не 800)")
                bom = calculate_bom_quantities(vid)
                found_models.append({
                    "model": vname,
                    "bom": bom
                })
                break
        else:
            print(f"   ❌ Не найдено: {model_search}")

# Собираем все уникальные материалы
all_materials = set()
for m in found_models:
    all_materials.update(m["bom"].keys())

# Категоризация материалов
def get_category(name):
    name_lower = name.lower()
    if 'плёнка' in name_lower or 'пленка' in name_lower:
        return '1. Плёнки'
    elif 'мдф' in name_lower:
        return '2. МДФ'
    elif 'клей' in name_lower:
        return '3. Клей'
    elif 'стекло' in name_lower:
        return '4. Стекло'
    elif 'упаков' in name_lower:
        return '5. Упаковка'
    elif 'уплотнитель' in name_lower or 'силикон' in name_lower:
        return '6. Уплотнители'
    elif 'шуруп' in name_lower or 'заглушка' in name_lower:
        return '7. Крепёж'
    elif 'гофр' in name_lower:
        return '8. Гофра'
    elif 'брус' in name_lower or 'заготовк' in name_lower or 'лес' in name_lower:
        return '9. Древесина'
    else:
        return '99. Прочее'

# Сортируем материалы по категории
materials_with_cat = [(mat, get_category(mat)) for mat in all_materials]
materials_with_cat.sort(key=lambda x: (x[1], x[0]))

print(f"\n📦 Всего уникальных материалов: {len(all_materials)}")

# Создаём CSV
output_file = OUTPUT_DIR / "bom_models_800.csv"

with open(output_file, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f, delimiter=";")
    
    # Заголовок
    header = ["Категория", "Материал"] + [m["model"][:50] for m in found_models]
    writer.writerow(header)
    
    # Данные - количество на 1 единицу, сгруппированные по категории
    current_cat = None
    for material, category in materials_with_cat:
        if category != current_cat:
            writer.writerow([])  # Пустая строка между категориями
            current_cat = category
        
        row = [category, material]
        for model in found_models:
            qty = model["bom"].get(material, 0)
            if qty > 0:
                row.append(f"{qty:.4f}".replace(".", ","))
            else:
                row.append("")
        writer.writerow(row)
    
    # Итоги
    writer.writerow([])
    writer.writerow(["", "Всего материалов"] + [len(m["bom"]) for m in found_models])

print(f"\n✅ Сохранено: {output_file}")
print(f"   {len(found_models)} моделей")
print(f"   {len(all_materials)} материалов")
print("\n   Материалы сгруппированы по категориям!")
print(f"   {len(found_models)} моделей")
print(f"   {len(all_materials)} материалов")
print("\n   Теперь в ячейках - количество на 1 единицу продукции!")
