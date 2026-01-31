# -*- coding: utf-8 -*-
"""
БЕЗОПАСНАЯ ПРОВЕРКА buyPrice из API МойСклад
Только GET запрос - ничего не записывает и не меняет!
"""
import requests
from getpass import getpass

print("=" * 50)
print("ПРОВЕРКА buyPrice (ТОЛЬКО ЧТЕНИЕ)")
print("=" * 50)

token = getpass("Введите токен МойСклад: ")

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# GET запрос - только чтение!
print("\nЗапрос продуктов М355...")
url = "https://api.moysklad.ru/api/remap/1.2/entity/product?limit=5&filter=name~М355"
resp = requests.get(url, headers=headers)

if resp.status_code == 200:
    data = resp.json()
    print(f"Получено {len(data.get('rows', []))} продуктов:\n")
    
    for item in data.get('rows', [])[:5]:
        name = item.get('name', '')[:60]
        buy_price = item.get('buyPrice', {})
        
        if buy_price:
            value = buy_price.get('value', 0) / 100  # МойСклад хранит в копейках
            currency = buy_price.get('currency', {}).get('meta', {}).get('href', '')
            print(f"  {name}")
            print(f"    buyPrice: {value} (raw: {buy_price})")
        else:
            print(f"  {name}")
            print(f"    buyPrice: НЕ ЗАДАНА")
        print()
else:
    print(f"Ошибка: {resp.status_code}")
    print(resp.text[:300])
