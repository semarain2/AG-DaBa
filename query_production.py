"""
Query production-related tables from BigQuery and display samples
"""
from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"

creds = service_account.Credentials.from_service_account_file(
    str(CREDENTIALS_FILE),
    scopes=["https://www.googleapis.com/auth/bigquery.readonly"]
)
client = bigquery.Client(credentials=creds, project=PROJECT_ID)

print("=" * 70)
print("ПРОИЗВОДСТВЕННЫЕ ДАННЫЕ В BIGQUERY")
print("=" * 70)

# 1. Техкарты (Processing Plans)
print("\n1. ТЕХКАРТЫ (brv_processingplan)")
print("-" * 50)
query = f"""
SELECT id, name, pathName, cost
FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan`
WHERE COALESCE(archived, 'false') != 'true'
ORDER BY name LIMIT 5
"""
for row in client.query(query).result():
    print(f"  {row.name[:50]} | Путь: {row.pathName} | Стоимость: {row.cost}")

# 2. Заказы на производство
print("\n2. ЗАКАЗЫ НА ПРОИЗВОДСТВО (brv_processingorder)")
print("-" * 50)
query = f"""
SELECT id, name, moment, quantity, JSON_EXTRACT_SCALAR(state, '$.name') as state_name
FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingorder`
WHERE applicable = 'true'
ORDER BY moment DESC LIMIT 5
"""
for row in client.query(query).result():
    print(f"  {row.name} | {row.moment} | Кол-во: {row.quantity} | Статус: {row.state_name}")

# 3. Производственные задания
print("\n3. ПРОИЗВОДСТВЕННЫЕ ЗАДАНИЯ (brv_productiontask)")
print("-" * 50)
query = f"""
SELECT id, name, moment, JSON_EXTRACT_SCALAR(state, '$.name') as state_name
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
WHERE applicable = 'true'
ORDER BY moment DESC LIMIT 5
"""
for row in client.query(query).result():
    print(f"  {row.name[:60]} | {row.moment} | Статус: {row.state_name}")

# 4. Выполнение этапов
print("\n4. ВЫПОЛНЕНИЕ ЭТАПОВ (brv_productionstagecompletion)")
print("-" * 50)
query = f"""
SELECT id, name, moment, sum
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion`
WHERE applicable = 'true'
ORDER BY moment DESC LIMIT 5
"""
for row in client.query(query).result():
    print(f"  {row.name[:50]} | {row.moment} | Сумма: {row.sum}")

# 5. Этапы/Станки
print("\n5. ЭТАПЫ / СТАНКИ (brv_processingstage)")
print("-" * 50)
query = f"""
WITH latest AS (
    SELECT id, MAX(event_moment) as max_m
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` GROUP BY id
)
SELECT s.id, s.name, s.externalCode
FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` s
JOIN latest l ON s.id = l.id AND s.event_moment = l.max_m
WHERE COALESCE(s.archived, 'false') != 'true'
ORDER BY s.name LIMIT 10
"""
for row in client.query(query).result():
    print(f"  {row.name} (код: {row.externalCode})")

# 6. Техпроцессы
print("\n6. ТЕХПРОЦЕССЫ (brv_processingprocess)")
print("-" * 50)
query = f"""
WITH latest AS (
    SELECT id, MAX(event_moment) as max_m
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess` GROUP BY id
)
SELECT p.id, p.name
FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess` p
JOIN latest l ON p.id = l.id AND p.event_moment = l.max_m
WHERE COALESCE(p.archived, 'false') != 'true'
ORDER BY p.name LIMIT 5
"""
for row in client.query(query).result():
    print(f"  {row.name}")

# 7. Статистика по статусам
print("\n7. СТАТУСЫ ЗАДАНИЙ (Статус производства)")
print("-" * 50)
query = f"""
SELECT JSON_EXTRACT_SCALAR(state, '$.name') as status, COUNT(*) as cnt
FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
WHERE applicable = 'true' AND state IS NOT NULL
GROUP BY status ORDER BY cnt DESC LIMIT 10
"""
for row in client.query(query).result():
    print(f"  {row.status}: {row.cnt} заданий")

# 8. Оплата труда (из этапов техкарт)
print("\n8. ОПЛАТА ТРУДА (labourCost из brv_processingplan_stages)")
print("-" * 50)
query = f"""
SELECT s.entity_id, s.labourCost, s.cost, s.standardHour
FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages` s
WHERE s.labourCost IS NOT NULL AND CAST(s.labourCost AS FLOAT64) > 0
ORDER BY CAST(s.labourCost AS FLOAT64) DESC
LIMIT 5
"""
for row in client.query(query).result():
    print(f"  Техкарта ID: {row.entity_id[:8]}... | Оплата труда: {row.labourCost} | Стоимость: {row.cost}")

print("\n" + "=" * 70)
print("ГОТОВО")
print("=" * 70)
