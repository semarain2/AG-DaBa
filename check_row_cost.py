# -*- coding: utf-8 -*-
"""
ПРОВЕРКА productionRow - ищем себестоимость
Только GET запросы!
"""
import requests
from getpass import getpass

print("=" * 50)
print("ПРОВЕРКА productionRow (НОВЫЙ СКРИПТ)")
print("=" * 50)

token = getpass("Введите токен МойСклад: ")

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# 1. Получаем задание (берем последнее, чтобы данные были свежие)
print("\n1. Запрос последнего производственного задания...")
resp = requests.get(
    "https://api.moysklad.ru/api/remap/1.2/entity/productiontask?limit=1&order=moment,desc",
    headers=headers
)

if resp.status_code != 200:
    print(f"Ошибка получения задания: {resp.status_code}")
    exit()

task = resp.json()['rows'][0]
task_id = task['id']
print(f"Задание: {task.get('name', '')[:50]} ({task.get('moment','')})")

# 2. Получаем productionrows это задания
print(f"\n2. Запрос productionrows для задания {task_id}...")
rows_url = f"https://api.moysklad.ru/api/remap/1.2/entity/productiontask/{task_id}/productionrows"
resp2 = requests.get(rows_url, headers=headers)

if resp2.status_code != 200:
    print(f"Ошибка получения строк: {resp2.status_code}")
    exit()

rows = resp2.json().get('rows', [])
print(f"Получено {len(rows)} строк\n")

# 3. Выводим поля первой строки
if rows:
    row = rows[0]
    print(f"--- Production Row 1 ---")
    for key, val in sorted(row.items()):
        if key == 'meta':
            continue
        if isinstance(val, dict) and 'meta' in val:
             # Попробуем показать имя, если это ссылка
             href = val.get('meta', {}).get('href', '')
             type_name = val.get('meta', {}).get('type', 'unknown')
             print(f"  {key}: [{type_name}]")
        else:
            print(f"  {key}: {val}")
else:
    print("Строк productionrows не найдено в этом задании.")
