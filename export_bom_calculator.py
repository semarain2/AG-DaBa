"""
Экспорт BOM в Excel с калькулятором по размерам
===============================================
Лист 1: Матрица BOM
Лист 2: Калькулятор - модель x размеры
"""
import json
from pathlib import Path
from collections import defaultdict
import re

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("❌ Установите openpyxl: pip install openpyxl")
    exit(1)

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")

# Базовые модели (без размера)
MODEL_BASES = [
    ("103 ПЭТ стекло", "Полотно 103 ПЭТ (ПЭТ, стекло"),
    ("103 ПЭТ глухое", "Полотно 103 ПЭТ (ПЭТ, глухое"),
    ("103 Эмаль стекло", "Полотно 103 Эмаль (Эмаль, стекло"),
    ("103 Эмаль глухое", "Полотно 103 Эмаль (Эмаль, глухое"),
    ("502/4 Белый", "Полотно 502/4 (Белый(710)"),
    ("502/4 Лиственница", "Полотно 502/4 (Лиственница"),
    ("502/4 Дуб", "Полотно 502/4 (Дуб"),
    ("508/4 Лиственница", "Полотно 508/4 (Лиственница"),
    ("508/4 Дуб", "Полотно 508/4 (Дуб"),
    ("538/4", "Полотно 538/4"),
    ("355/1 Белый", "Полотно 355/1 (Белый"),
    ("355/2 Белый", "Полотно 355/2 (Белый"),
    ("323/1 Белый", "Полотно 323/1 (Белый"),
    ("323/2 Белый", "Полотно 323/2 (Белый"),
    ("325/1 Лиственница", "Полотно 325/1 (Лиственница"),
    ("325/2 Лиственница", "Полотно 325/2 (Лиственница"),
    ("320/2 Белый", "Полотно 320/2 (Белый"),
    ("382/1 Белый", "Полотно 382/1 (Белый"),
]

SIZES = ["400", "600", "700", "800", "900"]

# Справочник
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants = {v["id"]: v["name"] for v in json.load(f)}
except:
    variants = {}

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
    if visited is None:
        visited = set()
    if product_id in visited:
        return {}
    visited.add(product_id)
    
    bom = defaultdict(float)
    prod_stages = product_to_stages.get(product_id, [])
    
    if not prod_stages:
        name = variants.get(product_id, product_id[:12])
        return {name: 1.0}
    
    all_ratios = defaultdict(list)
    
    for stage in prod_stages:
        prod_qty = 0
        for prod in stage.get("products_rows", []):
            pid = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
            if pid == product_id:
                prod_qty = prod.get("producedQuantity", 0)
                break
        
        if prod_qty <= 0:
            continue
        
        for mat in stage.get("materials_rows", []):
            mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
            mat_qty = mat.get("consumedQuantity", 0)
            if mat_id and mat_qty > 0:
                ratio = mat_qty / prod_qty
                all_ratios[mat_id].append(ratio)
    
    for mat_id, ratios in all_ratios.items():
        avg_ratio = sum(ratios) / len(ratios)
        sub_bom = calculate_bom_quantities(mat_id, visited.copy())
        for raw_name, raw_ratio in sub_bom.items():
            bom[raw_name] += avg_ratio * raw_ratio
    
    return dict(bom)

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

# Ищем модели по базе + размер
print("\n🔍 Поиск моделей...")
# Словарь: (база, размер) -> BOM
model_size_bom = {}
all_found_models = []

for short_name, search_pattern in MODEL_BASES:
    for size in SIZES:
        # Ищем модель с этим размером
        for vid, vname in variants.items():
            if search_pattern in vname and size in vname:
                bom = calculate_bom_quantities(vid)
                if bom:
                    key = (short_name, size)
                    model_size_bom[key] = {
                        "id": vid,
                        "full_name": vname,
                        "bom": bom
                    }
                    all_found_models.append({
                        "short_name": short_name,
                        "size": size,
                        "full_name": vname,
                        "bom": bom
                    })
                    print(f"   ✅ {short_name} {size}")
                    break

print(f"\n   Найдено {len(model_size_bom)} комбинаций")

# Собираем все материалы
all_materials = set()
for data in model_size_bom.values():
    all_materials.update(data["bom"].keys())

materials_with_cat = [(mat, get_category(mat)) for mat in all_materials]
materials_with_cat.sort(key=lambda x: (x[1], x[0]))

print(f"   {len(all_materials)} уникальных материалов")

# Создаём Excel
print("\n📊 Создание Excel...")
wb = Workbook()

# Стили
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
header_font = Font(bold=True, color="FFFFFF")
input_fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
result_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

# === ЛИСТ 1: Матрица BOM ===
ws1 = wb.active
ws1.title = "BOM Матрица"

# Заголовки
ws1.cell(row=1, column=1, value="Модель").font = header_font
ws1.cell(row=1, column=1).fill = header_fill
ws1.cell(row=1, column=2, value="Размер").font = header_font
ws1.cell(row=1, column=2).fill = header_fill

col = 3
for material, category in materials_with_cat:
    cell = ws1.cell(row=1, column=col, value=material[:40])
    cell.font = Font(bold=True, size=8)
    cell.alignment = Alignment(textRotation=90)
    ws1.column_dimensions[get_column_letter(col)].width = 4
    col += 1

# Данные
row_idx = 2
for model in all_found_models:
    ws1.cell(row=row_idx, column=1, value=model["short_name"])
    ws1.cell(row=row_idx, column=2, value=model["size"])
    
    col = 3
    for material, category in materials_with_cat:
        qty = model["bom"].get(material, 0)
        if qty > 0:
            cell = ws1.cell(row=row_idx, column=col, value=round(qty, 4))
            cell.number_format = '0.0000'
            cell.font = Font(size=8)
        col += 1
    row_idx += 1

ws1.column_dimensions['A'].width = 25
ws1.column_dimensions['B'].width = 8

# === ЛИСТ 2: Калькулятор ===
ws2 = wb.create_sheet("Калькулятор")

# Заголовок ввода
ws2.cell(row=1, column=1, value="ВВЕДИТЕ КОЛИЧЕСТВО").font = Font(bold=True, size=14)

# Шапка - размеры
ws2.cell(row=3, column=1, value="Модель").font = header_font
ws2.cell(row=3, column=1).fill = header_fill
for i, size in enumerate(SIZES):
    cell = ws2.cell(row=3, column=i+2, value=size)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal='center')

# Строки моделей для ввода
input_start_row = 4
model_names_ordered = []
for short_name, _ in MODEL_BASES:
    if short_name not in model_names_ordered:
        model_names_ordered.append(short_name)

for row_offset, short_name in enumerate(model_names_ordered):
    row = input_start_row + row_offset
    ws2.cell(row=row, column=1, value=short_name)
    
    for col_offset, size in enumerate(SIZES):
        cell = ws2.cell(row=row, column=col_offset+2, value=0)
        cell.fill = input_fill
        cell.alignment = Alignment(horizontal='center')

ws2.column_dimensions['A'].width = 25
for i in range(len(SIZES)):
    ws2.column_dimensions[get_column_letter(i+2)].width = 10

# Результат
result_start_row = input_start_row + len(model_names_ordered) + 3

ws2.cell(row=result_start_row - 1, column=1, value="=== ИТОГО СЫРЬЯ ===").font = Font(bold=True, size=14)

ws2.cell(row=result_start_row, column=1, value="Категория").font = header_font
ws2.cell(row=result_start_row, column=1).fill = header_fill
ws2.cell(row=result_start_row, column=2, value="Материал").font = header_font
ws2.cell(row=result_start_row, column=2).fill = header_fill
ws2.cell(row=result_start_row, column=3, value="Нужно").font = header_font
ws2.cell(row=result_start_row, column=3).fill = header_fill

# Формулы расчёта
row_idx = result_start_row + 1
for material, category in materials_with_cat:
    ws2.cell(row=row_idx, column=1, value=category)
    ws2.cell(row=row_idx, column=2, value=material)
    
    # Строим формулу
    formula_parts = []
    for model_row_offset, short_name in enumerate(model_names_ordered):
        for size_col_offset, size in enumerate(SIZES):
            key = (short_name, size)
            if key in model_size_bom:
                qty = model_size_bom[key]["bom"].get(material, 0)
                if qty > 0:
                    input_cell = f"{get_column_letter(size_col_offset+2)}{input_start_row + model_row_offset}"
                    formula_parts.append(f"{input_cell}*{qty:.4f}")
    
    if formula_parts:
        # Разбиваем на части если слишком длинная формула
        if len(formula_parts) > 50:
            formula = "=" + "+".join(formula_parts[:50])
        else:
            formula = "=" + "+".join(formula_parts)
        cell = ws2.cell(row=row_idx, column=3)
        cell.value = formula
    else:
        cell = ws2.cell(row=row_idx, column=3, value=0)
    
    cell.number_format = '0.00'
    cell.fill = result_fill
    row_idx += 1

ws2.column_dimensions['B'].width = 50
ws2.column_dimensions['C'].width = 15

# Сохраняем
output_file = OUTPUT_DIR / "bom_calculator.xlsx"
wb.save(output_file)

print(f"\n✅ Сохранено: {output_file}")
print(f"   {len(model_size_bom)} комбинаций модель+размер")
print(f"   {len(all_materials)} материалов")
print("\n📋 Лист 1: Матрица BOM")
print("📋 Лист 2: Калькулятор")
print("   - Вводите количество в жёлтые ячейки")
print("   - Ниже автоматически считается сырьё")
