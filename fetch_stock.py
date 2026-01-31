"""
Загружает остатки сырья из МойСклад
"""
import json
import requests

TOKEN = input("Введите токен МойСклад: ").strip()

if not TOKEN:
    print("❌ Токен не введён!")
    exit(1)

headers = {
    'Authorization': f'Bearer {TOKEN}',
    'Content-Type': 'application/json'
}

print("Загружаем остатки...")

# Получаем остатки по всем товарам
all_stock = {}
offset = 0
limit = 1000

while True:
    url = f'https://api.moysklad.ru/api/remap/1.2/report/stock/all?limit={limit}&offset={offset}'
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        print(f"Ошибка: {response.status_code}")
        print(response.text[:500])
        break
    
    data = response.json()
    rows = data.get('rows', [])
    
    if not rows:
        break
    
    for row in rows:
        name = row.get('name', '')
        stock = row.get('stock', 0)
        if stock > 0:
            all_stock[name] = stock
    
    print(f"  Загружено: {offset + len(rows)}...")
    offset += limit
    
    if len(rows) < limit:
        break

print(f"\nВсего позиций с остатками: {len(all_stock)}")

# Сохраняем
with open('production_data/stock.json', 'w', encoding='utf-8') as f:
    json.dump(all_stock, f, ensure_ascii=False, indent=2)

print("✅ Сохранено в production_data/stock.json")

# Показываем примеры сырья
print("\nПримеры остатков МДФ:")
for name, qty in sorted(all_stock.items()):
    if 'МДФ' in name and ('2800' in name or '2070' in name) and 'мм' in name:
        print(f"  {name[:50]}: {qty}")
