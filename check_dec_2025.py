"""
Проверка выручки за декабрь 2025 через МойСклад API
"""
import requests
import getpass
from datetime import datetime

# Запрос токена
token = getpass.getpass("Введите токен МойСклад API: ")

headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json"
}

BASE_URL = "https://api.moysklad.ru/api/remap/1.2"

print("\n" + "="*60)
print("ПРОВЕРКА ВЫРУЧКИ ЗА ДЕКАБРЬ 2025")
print("="*60)

# Получаем организации
print("\n1. Организации:")
orgs_resp = requests.get(f"{BASE_URL}/entity/organization", headers=headers)
orgs = {o['id']: o['name'] for o in orgs_resp.json().get('rows', [])}
for oid, name in orgs.items():
    print(f"   {name}")

# Получаем отгрузки за декабрь 2025
print("\n2. Отгрузки (demand) за декабрь 2025:")
print("-"*60)

filter_param = "moment>=2025-12-01 00:00:00;moment<2026-01-01 00:00:00"
all_demands = []
offset = 0

while True:
    resp = requests.get(
        f"{BASE_URL}/entity/demand",
        headers=headers,
        params={"filter": filter_param, "limit": 1000, "offset": offset}
    )
    data = resp.json()
    rows = data.get('rows', [])
    if not rows:
        break
    all_demands.extend(rows)
    offset += len(rows)
    if len(rows) < 1000:
        break

print(f"   Всего отгрузок: {len(all_demands)}")

# Группируем по организации и applicable
by_org = {}
for d in all_demands:
    org_meta = d.get('organization', {}).get('meta', {}).get('href', '')
    org_id = org_meta.split('/')[-1] if org_meta else 'unknown'
    org_name = orgs.get(org_id, org_id[:20])
    applicable = d.get('applicable', False)
    
    key = (org_name, applicable)
    if key not in by_org:
        by_org[key] = {'count': 0, 'sum': 0}
    by_org[key]['count'] += 1
    by_org[key]['sum'] += d.get('sum', 0) / 100  # копейки в рубли

print("\n   По организациям (applicable=True):")
total_true = 0
for (org, appl), data in sorted(by_org.items()):
    if appl:
        print(f"   {org}: {data['count']} отгрузок, {data['sum']:,.2f} руб")
        total_true += data['sum']

print(f"\n   ИТОГО (applicable=True): {total_true:,.2f} руб")

print("\n   По организациям (applicable=False):")
for (org, appl), data in sorted(by_org.items()):
    if not appl:
        print(f"   {org}: {data['count']} отгрузок, {data['sum']:,.2f} руб")

# Проверяем розничные продажи
print("\n3. Розничные продажи (retaildemand) за декабрь 2025:")
print("-"*60)

all_retail = []
offset = 0
while True:
    resp = requests.get(
        f"{BASE_URL}/entity/retaildemand",
        headers=headers,
        params={"filter": filter_param, "limit": 1000, "offset": offset}
    )
    data = resp.json()
    rows = data.get('rows', [])
    if not rows:
        break
    all_retail.extend(rows)
    offset += len(rows)
    if len(rows) < 1000:
        break

if all_retail:
    retail_sum = sum(r.get('sum', 0) for r in all_retail if r.get('applicable', False)) / 100
    print(f"   Всего розничных продаж: {len(all_retail)}")
    print(f"   Сумма (applicable=True): {retail_sum:,.2f} руб")
else:
    print("   Нет розничных продаж")

# Проверяем возвраты
print("\n4. Возвраты покупателей (salesreturn) за декабрь 2025:")
print("-"*60)

all_returns = []
offset = 0
while True:
    resp = requests.get(
        f"{BASE_URL}/entity/salesreturn",
        headers=headers,
        params={"filter": filter_param, "limit": 1000, "offset": offset}
    )
    data = resp.json()
    rows = data.get('rows', [])
    if not rows:
        break
    all_returns.extend(rows)
    offset += len(rows)
    if len(rows) < 1000:
        break

if all_returns:
    returns_sum = sum(r.get('sum', 0) for r in all_returns if r.get('applicable', False)) / 100
    print(f"   Всего возвратов: {len(all_returns)}")
    print(f"   Сумма (applicable=True): {returns_sum:,.2f} руб")
else:
    print("   Нет возвратов")

print("\n" + "="*60)
print("ИТОГОВЫЙ РАСЧЕТ:")
print("="*60)
retail_sum = sum(r.get('sum', 0) for r in all_retail if r.get('applicable', False)) / 100 if all_retail else 0
returns_sum = sum(r.get('sum', 0) for r in all_returns if r.get('applicable', False)) / 100 if all_returns else 0

print(f"   Отгрузки:    {total_true:>15,.2f}")
print(f"   + Розница:   {retail_sum:>15,.2f}")
print(f"   - Возвраты:  {returns_sum:>15,.2f}")
print(f"   --------------------------------")
print(f"   = ВЫРУЧКА:   {total_true + retail_sum - returns_sum:>15,.2f}")
print()
