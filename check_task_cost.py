# -*- coding: utf-8 -*-
"""
ПРОВЕРКА productionRow - там может быть себестоимость
Только GET запросы!
"""
import requests
from getpass import getpass

print("=" * 50)
print("ПРОВЕРКА productionRow")
print("=" * 50)

token = getpass("Введите токен МойСклад: ")

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# 1. Получаем задание
print("\n1. Запрос задания...")
resp = requests.get(
    "https://api.moysklad.ru/api/remap/1.2/entity/productiontask?limit=1",
    headers=headers
)
task = resp.json()['rows'][0]
task_id = task['id']
print(f"Задание: {task.get('name', '')[:50]}")

# 2. Получаем productionrows
print("\n2. Запрос productionrows...")
rows_url = f"https://api.moysklad.ru/api/remap/1.2/entity/productiontask/{task_id}/productionrows"
resp2 = requests.get(rows_url, headers=headers)

if resp2.status_code != 200:
    print(f"Ошибка: {resp2.status_code}")
    exit()

rows = resp2.json().get('rows', [])
print(f"Получено {len(rows)} строк\n")

for i, row in enumerate(rows[:2]):
    print(f"--- Строка {i+1} ---")
    for key, val in sorted(row.items()):
        if key == 'meta':
            continue
        if isinstance(val, dict) and 'meta' in val:
            print(f"  {key}: (ссылка)")
        else:
            print(f"  {key}: {val}")
    print()
