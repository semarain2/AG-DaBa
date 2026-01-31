"""
Экспорт BOM в Google Sheets с интерполяцией недостающих размеров
=================================================================
"""
import json
from pathlib import Path
from collections import defaultdict
import re

try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    print("❌ Установите: pip install gspread google-auth")
    exit(1)

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
VARIANTS_FILE = Path("e:/AG/Big Query Da analytic/production_data/variants.json")
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
SHEET_URL = "https://docs.google.com/spreadsheets/d/1ZpFdxSYBDjnV-QrKm-G9GrGSw0oKLu4c9Nm4G2khUfU/edit"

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

# Погонаж (упорядочено: 5,5 -> 8 -> коробки МДФ 24 -> остальные)
POGONAZH = [
    # Наличники 5,5 мм
    ("Наличник 68х5,5 Белый", "Наличник 68х5,5х2150 (Белый(710))"),
    ("Наличник 68х5,5 Лиственница", "Наличник 68х5,5х2150 (Лиственница Белая(701))"),
    ("Наличник 68х5,5 Дуб", "Наличник 68х5,5х2150 (Дуб Эдисон серый(904))"),
    # Наличники 8 мм
    ("Наличник 68х8 Белый ТФ", "Наличник 68х8х2150 (Белый(710), ТФ)"),
    ("Наличник 68х8 810 ПВХ", "Наличник 68х8х2150 (Белый (810), ПВХ)"),
    ("Наличник фигурный 76х8 Белый", "Наличник фигурный 76х8х2150 (Белый(710))"),
    ("Наличник телескоп 70х8 Белый", "Наличник телескопический 70х8х2150х25 (Белый(710))"),
    ("Наличник телескоп фигурный 79х8", "Наличник телескоп фигурный 79х8х2150 (Белый(710))"),
    # Коробки МДФ 24 мм
    ("Коробка МДФ 24 Белый", "Коробка МДФ Упл. 69,5х24х2070 (Белый(710))"),
    ("Коробка МДФ 24 Лиственница", "Коробка МДФ Упл. 69,5х24х2070 (Лиственница Белая(701))"),
    ("Коробка МДФ 24 Дуб", "Коробка МДФ Упл. 69,5х24х2070 (Дуб Эдисон серый(904))"),
    ("Коробка МДФ 24 810 ПВХ", "Коробка МДФ Упл. 69,5х24х2070 (Белый (810), ПВХ)"),
    # Коробки дерево и телескоп
    ("Коробка дерево 28 Белый", "Коробка дерево 69,5х28х2070 (Белый(710), ФП)"),
    ("Коробка телескоп 70х24 Белый", "Коробка телескопическая 70х24х2070 (Белый(710))"),
    ("Коробка телескоп МДФ Дуб", "Коробка телескопическая МДФ 2070х69х26 (Дуб Эдисон серый(904))"),
]

SIZES = [400, 600, 700, 800, 900]
BASE_SIZE = 800  # Базовый размер для интерполяции

# Справочник
try:
    with open(VARIANTS_FILE, "r", encoding="utf-8") as f:
        variants = {v["id"]: v["name"] for v in json.load(f)}
except:
    variants = {}

# Остатки на складе
try:
    with open(Path("production_data") / "stock.json", "r", encoding="utf-8") as f:
        stock_data = json.load(f)
except:
    stock_data = {}

# Цены материалов
try:
    with open(Path("production_data") / "material_prices.json", "r", encoding="utf-8") as f:
        material_prices = json.load(f)
except:
    material_prices = {}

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

product_to_stages = defaultdict(list)
for stage in stages:
    for prod in stage.get("products_rows", []):
        prod_id = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if prod_id:
            product_to_stages[prod_id].append(stage)

def calculate_bom_quantities(product_id, visited=None):
    """
    Рассчитывает BOM с учётом:
    1. Распределения материалов между несколькими продуктами в одном этапе
    2. Использует ПЕРВЫЙ ПРОИЗВОДСТВЕННЫЙ этап (где материалы ≠ продукт)
    """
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
    
    # Ищем ПРОИЗВОДСТВЕННЫЙ этап (где материалы отличаются от продукта)
    stage = None
    for s in prod_stages:
        materials = s.get("materials_rows", [])
        if not materials:
            continue
        # Проверяем что материалы отличаются от продукта (это не перемещение)
        mat_ids = set()
        for mat in materials:
            mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
            if mat_id:
                mat_ids.add(mat_id)
        if product_id not in mat_ids:
            stage = s
            break
    
    if not stage:
        # Если не нашли производственный этап, берём первый с материалами
        for s in prod_stages:
            if s.get("materials_rows"):
                stage = s
                break
    
    if not stage:
        name = variants.get(product_id, product_id[:12])
        return {name: 1.0}
    
    # Находим количество НАШЕГО продукта в этом этапе
    my_prod_qty = 0
    for prod in stage.get("products_rows", []):
        pid = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if pid == product_id:
            my_prod_qty = prod.get("producedQuantity", 0)
            break
    
    if my_prod_qty <= 0:
        name = variants.get(product_id, product_id[:12])
        return {name: 1.0}
    
    # Считаем ОБЩЕЕ количество всех продуктов в этапе
    total_prod_qty = 0
    for prod in stage.get("products_rows", []):
        total_prod_qty += prod.get("producedQuantity", 0)
    
    # Доля нашего продукта в общем производстве
    my_share = my_prod_qty / total_prod_qty if total_prod_qty > 0 else 1.0
    
    for mat in stage.get("materials_rows", []):
        mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        mat_qty = mat.get("consumedQuantity", 0)
        if mat_id and mat_qty > 0:
            # Расход материала на наш продукт = общий расход * наша доля / наше количество
            my_mat_qty = mat_qty * my_share
            ratio = my_mat_qty / my_prod_qty
            
            sub_bom = calculate_bom_quantities(mat_id, visited.copy())
            for raw_name, raw_ratio in sub_bom.items():
                bom[raw_name] += ratio * raw_ratio
    
    return dict(bom)

def calculate_production_tasks(product_id, visited=None):
    """
    Рассчитывает производственные задания - сколько полуфабрикатов нужно произвести.
    Возвращает словарь: {название_полуфабриката: количество_на_1_готовое_изделие}
    """
    if visited is None:
        visited = set()
    if product_id in visited:
        return {}
    visited.add(product_id)
    
    tasks = {}
    prod_stages = product_to_stages.get(product_id, [])
    
    if not prod_stages:
        return {}  # Сырьё - не производственное задание
    
    # Ищем ПРОИЗВОДСТВЕННЫЙ этап (где материалы отличаются от продукта)
    stage = None
    for s in prod_stages:
        materials = s.get("materials_rows", [])
        if not materials:
            continue
        mat_ids = set()
        for mat in materials:
            mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
            if mat_id:
                mat_ids.add(mat_id)
        if product_id not in mat_ids:
            stage = s
            break
    
    if not stage:
        for s in prod_stages:
            if s.get("materials_rows"):
                stage = s
                break
    
    if not stage:
        return {}
    
    # Находим количество НАШЕГО продукта
    my_prod_qty = 0
    for prod in stage.get("products_rows", []):
        pid = get_id(prod.get("assortment", {}).get("meta", {}).get("href", ""))
        if pid == product_id:
            my_prod_qty = prod.get("producedQuantity", 0)
            break
    
    if my_prod_qty <= 0:
        return {}
    
    total_prod_qty = sum(p.get("producedQuantity", 0) for p in stage.get("products_rows", []))
    my_share = my_prod_qty / total_prod_qty if total_prod_qty > 0 else 1.0
    
    for mat in stage.get("materials_rows", []):
        mat_id = get_id(mat.get("assortment", {}).get("meta", {}).get("href", ""))
        mat_qty = mat.get("consumedQuantity", 0)
        if mat_id and mat_qty > 0:
            mat_name = variants.get(mat_id)
            if not mat_name:
                continue  # Пропускаем материалы без названий
            my_mat_qty = mat_qty * my_share
            ratio = my_mat_qty / my_prod_qty
            
            # Добавляем этот полуфабрикат
            tasks[mat_name] = ratio
            
            # Рекурсивно получаем полуфабрикаты нижнего уровня
            sub_tasks = calculate_production_tasks(mat_id, visited.copy())
            for sub_name, sub_ratio in sub_tasks.items():
                if sub_name in tasks:
                    tasks[sub_name] += ratio * sub_ratio
                else:
                    tasks[sub_name] = ratio * sub_ratio
    
    return tasks

def simplify_material_name(name):
    """Сокращает название материала"""
    import re
    
    # Нормализация немецких названий пленок на русские
    german_to_russian = {
        'WeiB': 'Пленка ФП Белый (710)',  # WeiB = Weiß = Белый
        'Weib': 'Пленка ФП Белый (710)',
        'Weiß': 'Пленка ФП Белый (710)',
        '00732V': '',  # артикул - убираем
    }
    
    short = name
    for german, russian in german_to_russian.items():
        if german in name:
            if russian:
                short = russian
            else:
                short = short.replace(german, '')
    
    # ЛМДФ -> МДФ
    short = short.replace("ЛМДФ", "МДФ").replace("лмдф", "мдф")
    
    # Убираем скобки с деталями размеров
    short = re.sub(r'\([^)]*\d+мм[^)]*\)', '', short)
    short = re.sub(r'\([^)]*\d+ мм[^)]*\)', '', short)
    
    # Убираем двойные пробелы
    short = re.sub(r'\s+', ' ', short).strip()
    
    # Сокращения
    replacements = {
        "Упаковочная пленка": "Упак.плёнка",
        "погонажная полурукав-термопленка": "",
        "отмногопиленный": "отпил",
        "отформатированное": "форм",
        "отформатированн": "форм",
        "краш-ое": "крашен",
        "отфрезерованный": "фрез",
        "Лиственница Белая": "Лист.Бел",
        "Дуб Эдисон серый": "Дуб Эдис",
        "Белый Стипл": "Бел.Стипл",
        "Белый(710)": "Бел710",
        "Белый (710)": "Бел710",
        "Белый (810)": "Бел810",
        "(ФП,": "(ФП",
        "(ППЛ полипропилен,": "(ППЛ",
        "ППЛ полипропилен": "ППЛ",
        "полипропилен": "ПП",
        "телескопический": "телескоп",
        "Телескопический": "Телескоп",
        "телескопическая": "телескоп",
        "стабилизирующая планка": "стабпл",
        "на стоевой": "стоев",
        "на кубики": "куб",
        "глубина термопаза": "термоп",
        "оптимизированные": "оптим",
        "СТП-1637/прозр./70089/500п.м.": "",
        "Грей Вуд": "ГрейВуд",
        "Дарк Вуд Браун": "ДаркВуд",
        "Сильвер Вуд": "СильверВуд",
        "TF 10 IE-SFN-7PW UV//SSR": "",
        "104118-6703-0-2210": "",
        "65667V-2100": "",
        "(, ": "(",
        ", )": ")",
        "()": "",
        "  ": " ",
    }
    
    for old, new in replacements.items():
        short = short.replace(old, new)
    
    # Убираем двойные пробелы снова
    short = re.sub(r'\s+', ' ', short).strip()
    
    # Ограничиваем длину
    if len(short) > 50:
        short = short[:47] + "..."
    
    return short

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
            return False
    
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
                return False
        
        # Проверяем что это базовая плёнка
        for pattern in base_film_patterns:
            if pattern in name_lower:
                return True
        
        # Если не нашли паттерн базовой - всё равно считаем сырьём, если не попало в нарезку
        # (слишком строгий фильтр отсекает валидные пленки 810 и другие)
        return True
    
    return True

def get_category(name):
    name_lower = name.lower()
    if 'плёнка' in name_lower or 'пленка' in name_lower or 'weib' in name_lower:
        return '1. Плёнки'
    elif 'мдф' in name_lower or 'лмдф' in name_lower:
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

# Ищем модели
print("\n🔍 Поиск моделей...")
model_size_bom = {}

for short_name, search_pattern in MODEL_BASES:
    for size in SIZES:
        for vid, vname in variants.items():
            if search_pattern in vname and str(size) in vname:
                bom = calculate_bom_quantities(vid)
                if bom:
                    model_size_bom[(short_name, size)] = bom
                    print(f"   ✅ {short_name} {size}")
                    break

print(f"\n   Найдено: {len(model_size_bom)} комбинаций полотен")

# Ищем погонаж (без размеров)
print("\n🔍 Поиск погонажа...")
pogonazh_bom = {}

for short_name, search_pattern in POGONAZH:
    for vid, vname in variants.items():
        if search_pattern in vname or vname in search_pattern:
            bom = calculate_bom_quantities(vid)
            if bom:
                pogonazh_bom[short_name] = bom
                print(f"   ✅ {short_name}")
                break
    else:
        print(f"   ❌ {short_name}")

print(f"\n   Найдено: {len(pogonazh_bom)} видов погонажа")

# Интерполяция недостающих размеров
print("\n🔄 Интерполяция недостающих размеров...")

for short_name, _ in MODEL_BASES:
    # Находим базовый размер для этой модели
    base_bom = None
    base_size_found = None
    
    # Ищем 800, затем ближайший доступный
    for try_size in [800, 700, 900, 600, 400]:
        if (short_name, try_size) in model_size_bom:
            base_bom = model_size_bom[(short_name, try_size)]
            base_size_found = try_size
            break
    
    if not base_bom:
        print(f"   ⚠️ {short_name}: нет данных вообще")
        continue
    
    # Интерполируем недостающие размеры
    for size in SIZES:
        if (short_name, size) not in model_size_bom:
            # Масштабируем относительно размера
            scale = size / base_size_found
            
            interpolated_bom = {}
            for material, qty in base_bom.items():
                # Некоторые материалы масштабируются по размеру (пленка, МДФ)
                # Другие фиксированные (крепёж, клей на единицу)
                mat_lower = material.lower()
                
                if any(x in mat_lower for x in ['пленка', 'плёнка', 'мдф', 'стекло', 'упаков']):
                    # Масштабируемые материалы
                    interpolated_bom[material] = qty * scale
                else:
                    # Фиксированные материалы
                    interpolated_bom[material] = qty
            
            model_size_bom[(short_name, size)] = interpolated_bom
            print(f"   📐 {short_name} {size}: интерполировано от {base_size_found}")

# Собираем материалы (от полотен и погонажа) и сокращаем названия
all_materials_raw = set()
for bom in model_size_bom.values():
    all_materials_raw.update(bom.keys())
for bom in pogonazh_bom.values():
    all_materials_raw.update(bom.keys())

print(f"\n   {len(all_materials_raw)} сырьевых позиций")

# Функция проверки валидного названия
def is_valid_name(name):
    if not name:
        return False
    # Фильтруем ID (UUID-подобные строки) - 36 символов с 4 дефисами
    if len(name) == 36 and name.count('-') == 4:
        return False
    # Фильтруем короткие ID
    if len(name) < 15 and '-' in name and name.replace('-', '').isalnum():
        return False
    # Фильтруем обрезанные названия с висящими запятыми
    stripped = name.strip()
    if stripped.endswith(' ,') or stripped == '(' or stripped == ')':
        return False
    # Фильтруем слишком короткие названия (меньше 3 символов)
    if len(stripped) < 3:
        return False
    return True

# Фильтруем только базовое сырьё (убираем полуфабрикаты и невалидные названия)
raw_materials_only = [mat for mat in all_materials_raw if is_raw_material(mat) and is_valid_name(mat)]
print(f"   {len(raw_materials_only)} после фильтрации полуфабрикатов")

# Создаём маппинг только для сырья
material_short_names = {}
for mat in raw_materials_only:
    short = simplify_material_name(mat)
    material_short_names[mat] = short

# Для отображения используем сокращённые уникальные названия
unique_short_names = sorted(set(material_short_names.values()))

# Маппинг: сокращённое название -> список оригинальных названий
short_to_original = {}
for orig, short in material_short_names.items():
    if short not in short_to_original:
        short_to_original[short] = []
    short_to_original[short].append(orig)

materials_with_cat = [(short, get_category(short)) for short in unique_short_names]
materials_with_cat.sort(key=lambda x: (x[1], x[0]))

print(f"   {len(unique_short_names)} уникальных материалов (после объединения)")

# Подключаемся к Google Sheets
print("\n📤 Подключение к Google Sheets...")

scopes = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

creds = Credentials.from_service_account_file(str(CREDENTIALS_FILE), scopes=scopes)
gc = gspread.authorize(creds)

# Открываем таблицу
sh = gc.open_by_url(SHEET_URL)

# Функция для получения суммарного количества по сокращённому названию
def get_qty_for_short_name(bom, short_name):
    """Суммирует количество всех материалов с данным сокращённым названием"""
    total = 0
    if short_name in short_to_original:
        for orig in short_to_original[short_name]:
            total += bom.get(orig, 0)
    return total

# === ЛИСТ 1: BOM Матрица ===
print("   Обновление листа 'BOM Матрица'...")

try:
    ws1 = sh.worksheet("BOM Матрица")
    ws1.clear()
except:
    ws1 = sh.add_worksheet("BOM Матрица", rows=500, cols=150)

# Готовим данные
data1 = []

# Заголовок
header = ["Тип", "Модель", "Размер"] + [mat for mat, cat in materials_with_cat]
data1.append(header)

# Данные полотен
model_names = list(dict.fromkeys([name for name, _ in MODEL_BASES]))
for short_name in model_names:
    for size in SIZES:
        key = (short_name, size)
        if key in model_size_bom:
            row = ["Полотно", short_name, size]
            for material, cat in materials_with_cat:
                qty = get_qty_for_short_name(model_size_bom[key], material)
                row.append(round(qty, 4) if qty > 0 else "")
            data1.append(row)

# Данные погонажа (с размерами)
pogonazh_sizes_bom = {
    "Наличник 68х5,5 Белый": 2150,
    "Наличник 68х8 Белый ТФ": 2150,
    "Наличник 68х5,5 Лиственница": 2150,
    "Наличник 68х5,5 Дуб": 2150,
    "Коробка МДФ 24 Белый": 2070,
    "Коробка дерево 28 Белый": 2070,
    "Коробка МДФ 24 Лиственница": 2070,
    "Коробка МДФ 24 Дуб": 2070,
    "Наличник телескоп 70х8 Белый": 2150,
    "Коробка телескоп 70х24 Белый": 2070,
    "Коробка телескоп МДФ Дуб": 2070,
    "Наличник фигурный 76х8 Белый": 2150,
    "Наличник телескоп фигурный 79х8": 2150,
    "Наличник 68х8 810 ПВХ": 2150,
    "Коробка МДФ 24 810 ПВХ": 2070,
}
pogonazh_names = list(dict.fromkeys([name for name, _ in POGONAZH]))
for short_name in pogonazh_names:
    if short_name in pogonazh_bom:
        size = pogonazh_sizes_bom.get(short_name, "-")
        row = ["Погонаж", short_name, size]
        for material, cat in materials_with_cat:
            qty = get_qty_for_short_name(pogonazh_bom[short_name], material)
            row.append(round(qty, 4) if qty > 0 else "")
        data1.append(row)

ws1.update('A1', data1, value_input_option='USER_ENTERED')

# === СБОР ПРОИЗВОДСТВЕННЫХ ЗАДАНИЙ ===
print("\n🔄 Сбор производственных заданий...")

# Собираем производственные задания для полотен
model_size_tasks = {}
for short_name in model_names:
    for size in SIZES:
        key = (short_name, size)
        if key in model_size_bom:
            # Ищем product_id по паттерну
            for model_name, pattern in MODEL_BASES:
                if model_name == short_name:
                    for vid, vname in variants.items():
                        if pattern in vname and str(size) in vname:
                            tasks = calculate_production_tasks(vid)
                            if tasks:
                                model_size_tasks[key] = tasks
                            break
                    break

# Собираем производственные задания для погонажа  
pogonazh_tasks = {}
for short_name, search_pattern in POGONAZH:
    for vid, vname in variants.items():
        if search_pattern in vname:
            tasks = calculate_production_tasks(vid)
            if tasks:
                pogonazh_tasks[short_name] = tasks
            break

# Собираем все уникальные полуфабрикаты
all_semifinished = set()
for tasks in model_size_tasks.values():
    all_semifinished.update(tasks.keys())
for tasks in pogonazh_tasks.values():
    all_semifinished.update(tasks.keys())

# Фильтруем - оставляем только полуфабрикаты (не сырьё) с русскими названиями
def is_valid_semifinished(name):
    if not name:
        return False
    # Фильтруем ID (UUID-подобные строки)
    if len(name) < 15 and '-' in name:
        return False
    # Фильтруем английские названия
    if name.isascii() and not any(c.isdigit() for c in name):
        return False
    # Фильтруем сырьё
    if is_raw_material(name):
        return False
    return True

semifinished_only = [sf for sf in all_semifinished if is_valid_semifinished(sf)]
semifinished_only.sort()

print(f"   {len(semifinished_only)} полуфабрикатов найдено")

# === ЛИСТ 2: Калькулятор ===
print("   Обновление листа 'Калькулятор'...")

try:
    ws2 = sh.worksheet("Калькулятор")
    # Очищаем только колонки A-H, не трогая данные после I
    ws2.batch_clear(["A:H"])
except:
    ws2 = sh.add_worksheet("Калькулятор", rows=300, cols=20)

data2 = []

# Заголовок полотен (сдвигаем в колонку B)
data2.append(["", "ПОЛОТНА"])
data2.append([])

# Шапка полотен (сдвигаем в колонку B)
header_row = ["", "Модель"] + [str(s) for s in SIZES]
data2.append(header_row)

# Определяем названия с типом/цветом для калькулятора
model_display_names = {
    "103 ПЭТ стекло": "Полотно 103 ПЭТ (ПЭТ, стекло)",
    "103 ПЭТ глухое": "Полотно 103 ПЭТ (ПЭТ, глухое)",
    "103 Эмаль стекло": "Полотно 103 Эмаль (Эмаль, стекло)",
    "103 Эмаль глухое": "Полотно 103 Эмаль (Эмаль, глухое)",
    "502/4 Белый": "Полотно 502/4 (Белый(710))",
    "502/4 Лиственница": "Полотно 502/4 (Лиственница Белая(701))",
    "502/4 Дуб": "Полотно 502/4 (Дуб Эдисон серый(904))",
    "508/4 Лиственница": "Полотно 508/4 (Лиственница Белая(701))",
    "508/4 Дуб": "Полотно 508/4 (Дуб Эдисон серый(904))",
    "538/4": "Полотно 538/4 (Белый Стипл(601))",
    "355/1 Белый": "Полотно 355/1 (Белый(710))",
    "355/2 Белый": "Полотно 355/2 (Белый(710))",
    "323/1 Белый": "Полотно 323/1 (Белый(710))",
    "323/2 Белый": "Полотно 323/2 (Белый(710))",
    "325/1 Лиственница": "Полотно 325/1 (Лиственница Белая(701))",
    "325/2 Лиственница": "Полотно 325/2 (Лиственница Белая(701))",
    "320/2 Белый": "Полотно 320/2 (Белый(710))",
    "382/1 Белый": "Полотно 382/1 (Белый(710))",
}

# Группы моделей для отступов
model_groups = [
    ["103 ПЭТ стекло", "103 ПЭТ глухое", "103 Эмаль стекло", "103 Эмаль глухое"],
    ["502/4 Белый", "502/4 Лиственница", "508/4 Лиственница", "502/4 Дуб", "508/4 Дуб", "538/4"],
    ["355/1 Белый", "355/2 Белый"],
    ["323/1 Белый", "323/2 Белый", "325/1 Лиственница", "325/2 Лиственница", "320/2 Белый"],
    ["382/1 Белый"],
]

# Строки для ввода полотен (сдвинуты в B) с отступами между группами
polotno_input_start_row = 4  # Строка в Google Sheets (1-indexed)
polotno_row_map = {}  # Маппинг: короткое имя -> номер строки в калькуляторе
current_row = polotno_input_start_row

for group_idx, group in enumerate(model_groups):
    for short_name in group:
        if short_name in model_names:
            display_name = model_display_names.get(short_name, short_name)
            # Формулы для автозаполнения из колонок K-O (размеры 400-900)
            # K=400, L=600, M=700, N=800, O=900
            size_formulas = [f"=K{current_row}", f"=L{current_row}", f"=M{current_row}", f"=N{current_row}", f"=O{current_row}"]
            row = ["", display_name] + size_formulas
            data2.append(row)
            polotno_row_map[short_name] = current_row
            current_row += 1
    # Добавляем пустую строку между группами (кроме последней)
    if group_idx < len(model_groups) - 1:
        data2.append([])
        current_row += 1

# Погонаж (сдвигаем заголовок в колонку B)
data2.append([])
data2.append(["", "ПОГОНАЖ"])
data2.append([])

# Размеры погонажа
pogonazh_sizes = {
    "Наличник 68х5,5 Белый": 2150,
    "Наличник 68х8 Белый ТФ": 2150,
    "Наличник 68х5,5 Лиственница": 2150,
    "Наличник 68х5,5 Дуб": 2150,
    "Коробка МДФ 24 Белый": 2070,
    "Коробка дерево 28 Белый": 2070,
    "Коробка МДФ 24 Лиственница": 2070,
    "Коробка МДФ 24 Дуб": 2070,
    "Наличник телескоп 70х8 Белый": 2150,
    "Коробка телескоп 70х24 Белый": 2070,
    "Коробка телескоп МДФ Дуб": 2070,
    "Наличник фигурный 76х8 Белый": 2150,
    "Наличник телескоп фигурный 79х8": 2150,
    "Наличник 68х8 810 ПВХ": 2150,
    "Коробка МДФ 24 810 ПВХ": 2070,
}
# Полные названия погонажа для отображения
pogonazh_display_names = {
    "Наличник 68х5,5 Белый": "Наличник 68х5,5х2150 (Белый(710))",
    "Наличник 68х8 Белый ТФ": "Наличник 68х8х2150 (Белый(710), ТФ)",
    "Наличник 68х5,5 Лиственница": "Наличник 68х5,5х2150 (Лиственница Белая(701))",
    "Наличник 68х5,5 Дуб": "Наличник 68х5,5х2150 (Дуб Эдисон серый(904))",
    "Коробка МДФ 24 Белый": "Коробка МДФ Упл. 69,5х24х2070 (Белый(710))",
    "Коробка дерево 28 Белый": "Коробка дерево 69,5х28х2070 (Белый(710), ФП)",
    "Коробка МДФ 24 Лиственница": "Коробка МДФ Упл. 69,5х24х2070 (Лиственница Белая(701))",
    "Коробка МДФ 24 Дуб": "Коробка МДФ Упл. 69,5х24х2070 (Дуб Эдисон серый(904))",
    "Наличник телескоп 70х8 Белый": "Наличник телескопический 70х8х2150х25 (Белый(710))",
    "Коробка телескоп 70х24 Белый": "Коробка телескопическая 70х24х2070 (Белый(710))",
    "Коробка телескоп МДФ Дуб": "Коробка телескопическая МДФ 2070х69х26 (Дуб Эдисон серый(904))",
    "Наличник фигурный 76х8 Белый": "Наличник фигурный 76х8х2150 (Белый(710))",
    "Наличник телескоп фигурный 79х8": "Наличник телескоп фигурный 79х8х2150 (Белый(710))",
    "Наличник 68х8 810 ПВХ": "Наличник 68х8х2150 (Белый (810), ПВХ)",
    "Коробка МДФ 24 810 ПВХ": "Коробка МДФ Упл. 69,5х24х2070 (Белый (810), ПВХ)",
}

# Группы погонажа для отступов
pogonazh_groups = [
    ["Наличник 68х5,5 Белый", "Наличник 68х8 Белый ТФ", "Наличник 68х5,5 Лиственница", "Наличник 68х5,5 Дуб",
     "Коробка МДФ 24 Белый", "Коробка дерево 28 Белый", "Коробка МДФ 24 Лиственница", "Коробка МДФ 24 Дуб"],
    ["Наличник телескоп 70х8 Белый", "Коробка телескоп 70х24 Белый", "Коробка телескоп МДФ Дуб"],
    ["Наличник фигурный 76х8 Белый", "Наличник телескоп фигурный 79х8"],
    ["Наличник 68х8 810 ПВХ", "Коробка МДФ 24 810 ПВХ"],  # ПВХ группа
]

# Шапка погонажа (сдвинута в B)
pogonazh_header = ["", "Изделие", "Размер", "Количество"]
data2.append(pogonazh_header)

pogonazh_input_start_row = len(data2) + 1
pogonazh_row_map = {}  # Маппинг: короткое имя -> номер строки
current_pog_row = pogonazh_input_start_row

for group_idx, group in enumerate(pogonazh_groups):
    group_has_items = False
    for short_name in group:
        # Показываем все позиции из групп (для планирования), даже если нет BOM
        display_name = pogonazh_display_names.get(short_name, short_name)
        size = pogonazh_sizes.get(short_name, "-")
        # Формула для привязки к колонке J (В План)
        qty_formula = f"=J{current_pog_row}"
        data2.append(["", display_name, size, qty_formula])
        pogonazh_row_map[short_name] = current_pog_row
        current_pog_row += 1
        group_has_items = True
    # Добавляем пустую строку между группами (кроме последней)
    if group_idx < len(pogonazh_groups) - 1 and group_has_items:
        data2.append([])
        current_pog_row += 1

data2.append([])
data2.append([])
data2.append(["ИТОГО СЫРЬЯ"])
data2.append(["Категория", "Материал", "Нужно", "Есть", "Докупить"])

# Создаём карту: (модель, размер) -> номер строки в BOM Матрице
# И погонаж -> номер строки
bom_row_map = {}
bom_row = 2  # Строка 1 - заголовок
for short_name in model_names:
    for size in SIZES:
        key = (short_name, size)
        if key in model_size_bom:
            bom_row_map[key] = bom_row
            bom_row += 1

# Погонаж в BOM матрице
pogonazh_bom_row_map = {}
for short_name in pogonazh_names:
    if short_name in pogonazh_bom:
        pogonazh_bom_row_map[short_name] = bom_row
        bom_row += 1

for mat_idx, (material, category) in enumerate(materials_with_cat):
    # Колонка материала в BOM Матрице (D, E, F, ... - т.к. A=Тип, B=Модель, C=Размер)
    mat_col_idx = mat_idx + 4  # A=Тип, B=Модель, C=Размер, D=первый материал
    mat_col_letter = ""
    idx = mat_col_idx - 1
    while idx >= 0:
        mat_col_letter = chr(ord('A') + idx % 26) + mat_col_letter
        idx = idx // 26 - 1
    
    # Формула для полотен (сдвинуты в B, данные начинаются с C)
    formula_parts = []
    for short_name in model_names:
        if short_name in polotno_row_map:
            model_input_row = polotno_row_map[short_name]
            for size_idx, size in enumerate(SIZES):
                key = (short_name, size)
                if key in model_size_bom and key in bom_row_map:
                    bom_row_num = bom_row_map[key]
                    input_col_letter = chr(ord('C') + size_idx)  # C, D, E, F, G (было B)
                    formula_parts.append(f"{input_col_letter}{model_input_row}*'BOM Матрица'!{mat_col_letter}{bom_row_num}")
    
    # Формула для погонажа (количество в колонке D)
    for short_name in pogonazh_names:
        if short_name in pogonazh_bom and short_name in pogonazh_bom_row_map and short_name in pogonazh_row_map:
            pog_input_row = pogonazh_row_map[short_name]
            bom_row_num = pogonazh_bom_row_map[short_name]
            formula_parts.append(f"D{pog_input_row}*'BOM Матрица'!{mat_col_letter}{bom_row_num}")
    
    if formula_parts:
        formula = "=" + "+".join(formula_parts[:150])
    else:
        formula = "0"
    
    # Находим остаток на складе (ищем по ключевым словам)
    stock_qty = 0
    material_lower = material.lower()
    # Нормализуем - убираем лишние пробелы
    material_norm = material.replace("( ", "(").replace(" )", ")")
    
    for stock_name, qty in stock_data.items():
        stock_lower = stock_name.lower()
        stock_norm = stock_name.replace("( ", "(").replace(" )", ")")
        
        # Точное совпадение (с нормализацией)
        if material_norm == stock_norm or material == stock_name:
            stock_qty = qty
            break
        
        # Частичное совпадение
        if material in stock_name or stock_name.startswith(material[:25]):
            stock_qty = qty
            break
        
        # Для МДФ проверяем размер листа
        if 'мдф' in material_lower and 'мдф' in stock_lower:
            if '2800' in material and '2070' in material:
                if '2800' in stock_name and '2070' in stock_name:
                    for thickness in ['03 мм', '3 мм', '5,5 мм', '08 мм', '8 мм', '10 мм', '18 мм', '22 мм', '25 мм', '28 мм']:
                        if thickness in material and thickness in stock_name:
                            stock_qty = qty
                            break
        
        # Для пленки - ищем по коду цвета (701, 710, 904 и т.д.)
        if 'пленк' in material_lower and 'пленк' in stock_lower:
            # Извлекаем код цвета
            import re
            mat_codes = re.findall(r'\((\d{3})\)', material)
            stock_codes = re.findall(r'\((\d{3})\)', stock_name)
            if mat_codes and stock_codes and mat_codes[0] == stock_codes[0]:
                # Совпадает код цвета, проверяем тип
                if any(t in material and t in stock_name for t in ['ФП', 'ПВХ', 'ПЭТ', 'ППЛ']):
                    stock_qty = qty
                    break
        
        if stock_qty > 0:
            break
    
    # Номер строки для этого материала
    raw_row_num = len(data2) + 1
    # Формула докупить = MAX(0, Нужно - Есть) - с точкой с запятой для русской локали
    shortage_formula = f"=MAX(0;C{raw_row_num}-D{raw_row_num})"
    
    data2.append([category, material, formula, stock_qty, shortage_formula])

# === ПРОИЗВОДСТВЕННЫЕ ЗАДАНИЯ ===
data2.append([])
data2.append([])
data2.append(["ПРОИЗВОДСТВЕННЫЕ ЗАДАНИЯ"])
data2.append(["Полуфабрикат", "Нужно произвести"])

import re

# Функция для получения короткого имени полуфабриката (для группировки)
# Сохраняем: тип материала, цвет. Убираем: размеры в мм
def get_short_semifinished_name(name):
    short = name
    
    # Извлекаем цвет из скобок (Белый, Лиственница, Дуб, и т.д.)
    color_match = re.search(r'(Белый\(?710\)?|Белый\(?810\)?|Белый Стипл|Лиственница|Дуб Эдисон|Грей Вуд|Сильвер Вуд)', name)
    color = color_match.group(1) if color_match else ""
    
    # Извлекаем тип материала (ФП, ПВХ, ППЛ)
    type_match = re.search(r'\b(ФП|ПВХ|ППЛ)\b', name)
    mat_type = type_match.group(1) if type_match else ""
    
    # Убираем скобки с размерами полностью
    short = re.sub(r'\s*\([^)]*\d+\s*мм[^)]*\)', '', short)
    short = re.sub(r'\s*\([^)]*\d+\s*mm[^)]*\)', '', short, flags=re.I)
    # Убираем двойные пробелы
    short = re.sub(r'\s+', ' ', short).strip()
    
    # Добавляем обратно цвет и тип если они были
    if color or mat_type:
        suffix = ", ".join(filter(None, [mat_type, color]))
        if suffix and suffix not in short:
            short = f"{short} ({suffix})"
    
    return short

# Группируем полуфабрикаты по короткому имени
grouped_tasks = {}
for semifinished in semifinished_only:
    short_name = get_short_semifinished_name(semifinished)
    if short_name not in grouped_tasks:
        grouped_tasks[short_name] = []
    grouped_tasks[short_name].append(semifinished)

# Функция для определения порядка сортировки по цвету
def get_color_sort_key(name):
    if "Белый(710)" in name or "Белый (710)" in name:
        return (0, name)
    elif "Белый(810)" in name or "Белый (810)" in name:
        return (1, name)
    elif "Лиственница" in name:
        return (2, name)
    elif "Дуб" in name:
        return (3, name)
    elif "Грей Вуд" in name or "Сильвер Вуд" in name:
        return (4, name)
    else:
        return (5, name)

# Для каждой группы создаём формулу (суммируем все варианты)
sorted_keys = sorted(grouped_tasks.keys(), key=get_color_sort_key)
for short_name in sorted_keys[:50]:  # Ограничиваем 50 позициями
    formula_parts = []
    
    for semifinished in grouped_tasks[short_name]:
        # Вклад от полотен
        for model_name in model_names:
            if model_name in polotno_row_map:
                model_input_row = polotno_row_map[model_name]
                for size_idx, size in enumerate(SIZES):
                    key = (model_name, size)
                    if key in model_size_tasks:
                        tasks = model_size_tasks[key]
                        if semifinished in tasks:
                            ratio = tasks[semifinished]
                            input_col_letter = chr(ord('C') + size_idx)
                            formula_parts.append(f"{input_col_letter}{model_input_row}*{ratio:.4f}".replace(".", ","))
        
        # Вклад от погонажа
        for pog_name in pogonazh_names:
            if pog_name in pogonazh_tasks and pog_name in pogonazh_row_map:
                tasks = pogonazh_tasks[pog_name]
                if semifinished in tasks:
                    ratio = tasks[semifinished]
                    pog_input_row = pogonazh_row_map[pog_name]
                    formula_parts.append(f"D{pog_input_row}*{ratio:.4f}".replace(".", ","))
    
    if formula_parts:
        formula = "=" + "+".join(formula_parts[:100])
    else:
        formula = "0"
    
    data2.append([short_name, formula])

ws2.update('A1', data2, value_input_option='USER_ENTERED')

# Форматирование
print("   Форматирование...")

# Жёлтый фон для ввода полотен (C-G, для каждой строки индивидуально)
for row_num in polotno_row_map.values():
    ws2.format(f'C{row_num}:G{row_num}', {
        "backgroundColor": {"red": 1.0, "green": 1.0, "blue": 0.8}
    })

# Жёлтый фон для ввода погонажа (колонка D - количество, для каждой строки)
for row_num in pogonazh_row_map.values():
    ws2.format(f'D{row_num}', {
        "backgroundColor": {"red": 1.0, "green": 1.0, "blue": 0.8}
    })

# === ЛИСТ СЕБЕСТОИМОСТЬ ===
print("   Обновление листа 'Себестоимость'...")
try:
    ws3 = sh.worksheet("Себестоимость")
    ws3.clear()
except:
    ws3 = sh.add_worksheet(title="Себестоимость", rows=1000, cols=10)

data3 = [["Модель", "Материал", "Кол-во (на 800)", "Ед.изм", "Цена закуп.", "Стоимость", "Итого на дверь"]]

# Считаем себестоимость для базового размера 800
for short_name in model_names:
    total_cost = 0
    # Получаем BOM для 800 размера
    key = (short_name, 800)
    if key in model_size_bom:
        bom = model_size_bom[key]
        
        first_row = True
        for mat_name, qty in bom.items():
            if not is_raw_material(mat_name) or not is_valid_name(mat_name):
                continue
                
            # Ищем цену
            price = 0
            
            # 1. Точное совпадение
            if mat_name in material_prices:
                price = material_prices[mat_name]['price']
            else:
                # 2. Поиск по нормализованному имени
                mat_lower = mat_name.lower()
                for p_name, p_data in material_prices.items():
                    if mat_name in p_name or p_name in mat_name:
                         price = p_data['price']
                         break
            
            cost = qty * price
            total_cost += cost
            
            row = [
                short_name if first_row else "", 
                mat_name, 
                qty, 
                "м2/шт/мп", 
                price, 
                cost, 
                ""
            ]
            data3.append(row)
            first_row = False
        
        # Строка итого для модели
        data3[-1][6] = total_cost
        data3.append(["", "", "", "", "", "", ""]) # Пустая строка между моделями

ws3.update('A1', data3, value_input_option='USER_ENTERED')
ws3.format("E:G", {"numberFormat": {"type": "NUMBER", "pattern": "#,##0.00"}})
ws3.format("A1:G1", {"textFormat": {"bold": True}})

print(f"\n✅ Готово!")
print(f"   Открыто: {SHEET_URL}")
print(f"   Лист 'BOM Матрица': полотна + погонаж x материалы")
print(f"   Лист 'Калькулятор': введите количество → получите сырьё")
