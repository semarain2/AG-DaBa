"""
Поиск модификации в МойСклад по названию или коду
"""
import requests
import urllib.parse

# Запрашиваем токен
TOKEN = input("Введите токен МойСклад: ").strip()

if not TOKEN:
    print("❌ Токен не введён!")
    exit(1)

headers = {
    'Authorization': f'Bearer {TOKEN}',
    'Content-Type': 'application/json; charset=utf-8',
}

print()
print("🔍 Поиск в МойСклад...")
print()

# Поиск по коду
code = "5211 68 8 2150 810"
print(f"Поиск по коду: {code}")
url = f'https://api.moysklad.ru/api/remap/1.2/entity/variant?filter=code={urllib.parse.quote(code)}'

response = requests.get(url, headers=headers)

if response.status_code == 200:
    data = response.json()
    rows = data.get('rows', [])
    print(f"Найдено: {len(rows)}")
    for r in rows:
        print(f"  Код: {r.get('code', '')}")
        print(f"  Название: {r.get('name', '')}")
        print(f"  ID: {r.get('id', '')}")
        print()
elif response.status_code == 401:
    print("❌ Ошибка авторизации - проверьте токен!")
else:
    print(f"Ошибка: {response.status_code}")
    print(response.text[:300])

# Получаем все варианты и ищем 810
print()
print("Ищем все варианты с '810' в названии...")
url2 = 'https://api.moysklad.ru/api/remap/1.2/entity/variant?limit=1000'
response2 = requests.get(url2, headers=headers)

if response2.status_code == 200:
    data = response2.json()
    rows = data.get('rows', [])
    
    found = [r for r in rows if '810' in r.get('name', '') and 'Наличник' in r.get('name', '')]
    print(f"Найдено наличников с 810: {len(found)}")
    for r in found:
        print(f"  {r.get('code', '')} | {r.get('name', '')}")
