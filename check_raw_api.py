"""
Проверка сырого ответа API paymentout на наличие даты начисления
"""
import requests
import getpass
import json

token = getpass.getpass("MoySklad API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

# Get one paymentout record
url = "https://api.moysklad.ru/api/remap/1.2/entity/paymentout"
response = requests.get(url, headers=headers, params={"limit": 1}, timeout=30)

if response.status_code == 200:
    data = response.json()
    rows = data.get("rows", [])
    if rows:
        print("Все поля первой записи paymentout:")
        print("="*60)
        record = rows[0]
        for key, value in sorted(record.items()):
            # Look for date fields
            if 'date' in key.lower() or 'incoming' in key.lower() or 'moment' in key.lower():
                print(f">>> {key}: {value}")
            else:
                print(f"    {key}: {str(value)[:60]}")
else:
    print(f"Ошибка: {response.status_code} - {response.text}")
