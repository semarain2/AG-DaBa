"""
Загружает закупочные цены (buyPrice) или цены из последних приемк (Supply) из МойСклад
"""
import json
import requests
import datetime

TOKEN = input("Введите токен МойСклад: ").strip()
if not TOKEN:
    print("❌ Токен не введён!")
    exit(1)

headers = {
    'Authorization': f'Bearer {TOKEN}',
    'Content-Type': 'application/json'
}

print("Загружаем цены закупки (из карточек товаров)...")
prices = {}

offset = 0
limit = 1000
while True:
    url = f'https://api.moysklad.ru/api/remap/1.2/entity/assortment?limit={limit}&offset={offset}'
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"Ошибка загрузки ассортимента: {response.status_code}")
        break
        
    data = response.json()
    rows = data.get('rows', [])
    if not rows:
        break
        
    for row in rows:
        name = row.get('name', '')
        buy_price = row.get('buyPrice', {}).get('value', 0) / 100.0  # Цена в копейках
        if buy_price > 0:
            prices[name] = {"price": buy_price, "source": "Card"}
            
    print(f"  Обработано: {offset + len(rows)}...")
    offset += limit
    if len(rows) < limit:
        break

print(f"Найдено цен в карточках: {len(prices)}")

# Сохраняем
with open('production_data/material_prices.json', 'w', encoding='utf-8') as f:
    json.dump(prices, f, ensure_ascii=False, indent=2)
    
print("✅ Цены сохранены в production_data/material_prices.json")
