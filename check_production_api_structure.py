"""
Скрипт для анализа полной структуры API productiontask и productionstagecompletion
Выводит все поля и вложенные объекты
"""

import requests
import json
from getpass import getpass

API_BASE = "https://api.moysklad.ru/api/remap/1.2"

def get_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/json"
    }

def api_get(token, endpoint, params=None):
    """GET запрос к API"""
    url = f"{API_BASE}{endpoint}"
    response = requests.get(url, headers=get_headers(token), params=params, timeout=60)
    response.raise_for_status()
    return response.json()

def analyze_structure(obj, prefix="", max_depth=3, depth=0):
    """Рекурсивный анализ структуры объекта"""
    if depth >= max_depth:
        return
    
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == 'meta':
                # Показываем href из meta
                if 'href' in value:
                    print(f"{prefix}{key}: {{href: {value['href'][:80]}...}}")
                continue
            if isinstance(value, dict):
                print(f"{prefix}{key}: dict")
                analyze_structure(value, prefix + "  ", max_depth, depth + 1)
            elif isinstance(value, list):
                print(f"{prefix}{key}: list[{len(value)} items]")
                if value and depth < max_depth - 1:
                    print(f"{prefix}  [0]:")
                    analyze_structure(value[0], prefix + "    ", max_depth, depth + 2)
            else:
                val_str = str(value)[:60] if value else "null"
                print(f"{prefix}{key}: {type(value).__name__} = {val_str}")
    elif isinstance(obj, list):
        if obj:
            print(f"{prefix}[0]:")
            analyze_structure(obj[0], prefix + "  ", max_depth, depth + 1)

def main():
    print("=" * 60)
    print("АНАЛИЗ СТРУКТУРЫ API: productiontask & productionstagecompletion")
    print("=" * 60)
    
    token = getpass("Введите токен МойСклад: ")
    
    # 1. Анализ productiontask
    print("\n" + "=" * 60)
    print("1. PRODUCTIONTASK (Производственные задания)")
    print("=" * 60)
    
    try:
        data = api_get(token, "/entity/productiontask", {"limit": 1, "expand": "productionRows,products"})
        if data.get("rows"):
            task = data["rows"][0]
            print(f"\nПример задания ID: {task.get('id')}")
            print(f"Название: {task.get('name')}")
            print("\nСтруктура полей:")
            analyze_structure(task, "  ", max_depth=4)
            
            # Сохраняем полную структуру в файл
            with open("productiontask_sample.json", "w", encoding="utf-8") as f:
                json.dump(task, f, ensure_ascii=False, indent=2)
            print("\n✓ Сохранено в productiontask_sample.json")
            
            # Проверяем products endpoint
            print("\n--- Проверка /products endpoint ---")
            products_data = api_get(token, f"/entity/productiontask/{task['id']}/products", {"limit": 5})
            print(f"Продукты в задании: {len(products_data.get('rows', []))} шт")
            if products_data.get("rows"):
                print("Структура products:")
                analyze_structure(products_data["rows"][0], "  ", max_depth=3)
            
            # Проверяем productionRows endpoint
            print("\n--- Проверка /productionrows endpoint ---")
            try:
                rows_data = api_get(token, f"/entity/productiontask/{task['id']}/productionrows", {"limit": 5})
                print(f"Production rows: {len(rows_data.get('rows', []))} шт")
                if rows_data.get("rows"):
                    print("Структура productionRows:")
                    analyze_structure(rows_data["rows"][0], "  ", max_depth=3)
            except Exception as e:
                print(f"productionrows endpoint error: {e}")
                
    except Exception as e:
        print(f"Ошибка: {e}")
    
    # 2. Анализ productionstagecompletion
    print("\n" + "=" * 60)
    print("2. PRODUCTIONSTAGECOMPLETION (Выполнение этапов производства)")
    print("=" * 60)
    
    try:
        data = api_get(token, "/entity/productionstagecompletion", {"limit": 1, "expand": "materials,products"})
        if data.get("rows"):
            completion = data["rows"][0]
            print(f"\nПример ID: {completion.get('id')}")
            print(f"Название: {completion.get('name')}")
            print("\nСтруктура полей:")
            analyze_structure(completion, "  ", max_depth=4)
            
            # Сохраняем полную структуру в файл
            with open("productionstagecompletion_sample.json", "w", encoding="utf-8") as f:
                json.dump(completion, f, ensure_ascii=False, indent=2)
            print("\n✓ Сохранено в productionstagecompletion_sample.json")
            
            # Проверяем materials endpoint
            print("\n--- Проверка /materials endpoint ---")
            try:
                materials_data = api_get(token, f"/entity/productionstagecompletion/{completion['id']}/materials", {"limit": 5})
                print(f"Материалы: {len(materials_data.get('rows', []))} шт")
                if materials_data.get("rows"):
                    print("Структура materials:")
                    analyze_structure(materials_data["rows"][0], "  ", max_depth=3)
            except Exception as e:
                print(f"materials endpoint error: {e}")
            
            # Проверяем products endpoint
            print("\n--- Проверка /products endpoint ---")
            try:
                products_data = api_get(token, f"/entity/productionstagecompletion/{completion['id']}/products", {"limit": 5})
                print(f"Продукты: {len(products_data.get('rows', []))} шт")
                if products_data.get("rows"):
                    print("Структура products:")
                    analyze_structure(products_data["rows"][0], "  ", max_depth=3)
            except Exception as e:
                print(f"products endpoint error: {e}")
                
    except Exception as e:
        print(f"Ошибка: {e}")
    
    print("\n" + "=" * 60)
    print("АНАЛИЗ ЗАВЕРШЁН")
    print("=" * 60)

if __name__ == "__main__":
    main()
