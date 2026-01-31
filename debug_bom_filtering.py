"""
Debug BOM filtering logic
"""
import json
import re

# Mocking the filtering functions from export_bom_gsheet.py
def is_valid_name(name):
    if not name:
        return False, "Empty"
    # Фильтруем ID (UUID-подобные строки) - 36 символов с 4 дефисами
    if len(name) == 36 and name.count('-') == 4:
        return False, "UUID"
    # Фильтруем короткие ID
    if len(name) < 15 and '-' in name and name.replace('-', '').isalnum():
        return False, "ShortID"
    # Фильтруем обрезанные названия с висящими скобками/запятыми
    stripped = name.strip()
    if stripped.endswith(' )') or stripped.endswith('( ') or stripped.endswith(' ,'):
        return False, "TrailingPunctuation"
    # Фильтруем английские названия без цифр (кроме Melamine)
    if name.isascii() and not any(c.isdigit() for c in name) and 'Melamine' not in name:
        return False, "EnglishNoDigits"
    # Фильтруем слишком короткие названия (меньше 5 символов)
    if len(stripped) < 5:
        return False, "TooShort"
    return True, "OK"

def is_raw_material(name):
    """Проверяет является ли материал базовым сырьём (не полуфабрикатом)"""
    name_lower = name.lower()
    
    # Ключевые слова полуфабрикатов (НЕ сырьё)
    semifinished_keywords = [
        # Полотна и двери (готовые и полуфабрикаты)
        'полотно прес', 'полотно прессованное', 'полотно обработанное',
        'полотно 103', 'полотно 320', 'полотно 323', 'полотно 325',
        'полотно 355', 'полотно 382', 'полотно 502', 'полотно 508', 'полотно 538',
        'чпу двери', 'чпу дверь',
        # Каркасы и сборки
        'каркас сбитый', 'каркас собранный',
        # Царги и вставки
        'вставка царговая окутанная', 'царга окутанная',
        # Филенки обработанные  
        'филенка окутанная', 'филенка на 502', 'филенка на 508', 'филенка на 538',
        # Штапики готовые
        'штапик вертикальный', 'штапик горизонтальный', 'штапик отформат',
        # Стоевые и поперечки готовые
        'стоевая квадратная', 'поперечка квадратная',
        # Брус обработанный
        'брус отфрезерованный',
        # Стекло обработанное
        'стекло м502', 'стекло м508', 'стекло м325', 'стекло м323', 
        'стекло отформатированное', 'стекло в размере',
        # Коробки полуфабрикаты
        'коробка фп обмотанная', 'коробка склеенная',
        # МДФ нарезанный
        'мдф 8 мм на вставку', 'мдф на вставку', 'мдф формый', 'мдф на поперечку',
        'мдф 28 мм форм', 'мдф отформат',
        # Другие полуфабрикаты
        'полуфабрикат', 'отторц', 'закром',
    ]
    
    for keyword in semifinished_keywords:
        if keyword in name_lower:
            return False, f"Keyword: {keyword}"
    
    # Для плёнок - только базовые рулоны (не нарезанные куски)
    if 'плёнка' in name_lower or 'пленка' in name_lower or 'weib' in name_lower:
        # Базовые плёнки содержат коды или конкретные ширины рулонов
        base_film_patterns = [
            'weib', '00732v', '65667v', '104118',  # Коды плёнок
            'пленка фп дуб', 'пленка фп лист',  # ФП плёнки
            'пленка пп,tf', 'пленка пп, tf', 'пленка пп,',  # ПП плёнки
            'пленка пвх',  # ПВХ плёнки
            'пленка ппл',  # ППЛ плёнки
            '1285 мм', '2100 мм', '2210 мм', '1260 мм',  # Ширины рулонов
            'входящий в себест',  # Маркер базового материала
        ]
        
        # Нарезанные куски (НЕ базовые) - исключаем
        cut_patterns = [
            'плёнка 275 мм', 'плёнка 295 мм', 'плёнка 380 мм', 'плёнка 400 мм',
            'плёнка 410 мм', 'плёнка 420 мм',
            'пленка дверная', 'пленка погонажная',
            'упаковочная пленка',
        ]
        
        for pattern in cut_patterns:
            if pattern in name_lower:
                return False, f"CutPattern: {pattern}"
        
        # Проверяем что это базовая плёнка
        for pattern in base_film_patterns:
            if pattern in name_lower:
                return True, "BaseFilm"
        
        # Если не нашли паттерн базовой - считаем нарезкой
        return False, "NoBasePattern"
    
    return True, "NonFilm"


# Load real data using the same logic as the main script (simplified)
with open("production_data_full/stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

with open("production_data/variants.json", "r", encoding="utf-8") as f:
    variants = {v["id"]: v["name"] for v in json.load(f)}

def get_id(href):
    if not href: return None
    parts = href.split("/variant/")
    if len(parts) > 1: return parts[1].split("?")[0]
    return None

# Reconstruct BOM logic briefly to get the set of materials
# This is a bit complex to replicate fully, but we can sample materials from stages
all_materials_seen = set()
for stage in stages:
    for mat in stage.get("materials_rows", []):
        mid = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        if mid:
            name = variants.get(mid, mid)
            all_materials_seen.add(name)

print(f"Total materials in system: {len(all_materials_seen)}")

print("\n--- Testing Filter ---")
passed_count = 0
failed_valid_count = 0
failed_raw_count = 0

for name in sorted(all_materials_seen):
    valid, v_reason = is_valid_name(name)
    if not valid:
        # print(f"Invalid: {name[:50]} -> {v_reason}")
        failed_valid_count += 1
        continue
        
    raw, r_reason = is_raw_material(name)
    if not raw:
        # Only print some examples of rejected "raw-looking" items
        if "МДФ" in name or "Пленка" in name:
            print(f"Rejected Raw: {name[:60]} -> {r_reason}")
        failed_raw_count += 1
        continue
        
    passed_count += 1
    # print(f"PASSED: {name[:60]}")

print(f"\nStats:")
print(f"Failed Validation: {failed_valid_count}")
print(f"Rejected as Semi-Finished: {failed_raw_count}")
print(f"PASSED: {passed_count}")
