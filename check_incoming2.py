"""
Поиск поля incomingDate в paymentout
"""
import requests
import getpass

token = getpass.getpass("MoySklad API Token: ")
headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

# Get paymentout with incomingDate filter
url = "https://api.moysklad.ru/api/remap/1.2/entity/paymentout"
response = requests.get(url, headers=headers, params={"limit": 5}, timeout=30)

if response.status_code == 200:
    data = response.json()
    rows = data.get("rows", [])
    print(f"Проверяю {len(rows)} записей на наличие incomingDate/executionDate:")
    print("="*70)
    
    for i, record in enumerate(rows):
        print(f"\nЗапись {i+1}: {record.get('name')}")
        # Check all keys for date-related fields
        for key in sorted(record.keys()):
            if 'date' in key.lower() or 'moment' in key.lower() or 'incoming' in key.lower() or 'execution' in key.lower():
                print(f"  {key}: {record[key]}")
else:
    print(f"Ошибка: {response.status_code} - {response.text}")
