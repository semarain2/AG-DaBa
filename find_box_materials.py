"""
Поиск материалов для коробок
"""
import json
from pathlib import Path

DATA_DIR = Path("e:/AG/Big Query Da analytic/production_data_full")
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
        return variants.get(parts[1].split("?")[0], parts[1][:12])
    return None

# Загружаем этапы
with open(DATA_DIR / "stages_full.json", "r", encoding="utf-8") as f:
    stages = json.load(f)

# Ищем продукцию с коробками 24мм и 26мм
print("🔍 Поиск коробок...")

for search_term in ["69,5х24", "69,5х26"]:
    print(f"\n{'='*60}")
    print(f"📦 Коробка {search_term}:")
    print("="*60)
    
    for stage in stages:
        for prod in stage.get("products_rows", []):
            prod_href = prod.get("assortment", {}).get("meta", {}).get("href", "")
            prod_name = get_name(prod_href)
            
            if prod_name and search_term in prod_name:
                print(f"\n✅ Продукт: {prod_name}")
                print(f"   Этап: {stage.get('name', '?')}")
                print(f"   Дата: {stage.get('moment', '')[:16]}")
                print("   📦 Материалы:")
                
                for mat in stage.get("materials_rows", []):
                    mat_href = mat.get("assortment", {}).get("meta", {}).get("href", "")
                    mat_name = get_name(mat_href)
                    mat_qty = mat.get("consumedQuantity", 0)
                    print(f"      • {mat_name}: {mat_qty} ед")
                
                break  # Только первый пример для каждого типа
