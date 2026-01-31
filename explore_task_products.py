"""
Исследовать связь между productiontask и его products
"""
from google.cloud import bigquery
from google.oauth2 import service_account

credentials = service_account.Credentials.from_service_account_file(
    "e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json",
    scopes=["https://www.googleapis.com/auth/bigquery"]
)
client = bigquery.Client(credentials=credentials, project="moysklad-cloudreports")

# 1. Проверяем есть ли таблица brv_productiontask_products
print("1. Ищем таблицы связанные с productiontask products...")
query1 = """
SELECT table_name 
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.TABLES`
WHERE table_name LIKE '%productiontask%'
ORDER BY table_name
"""
for row in client.query(query1).result():
    print(f"  - {row.table_name}")

# 2. Проверяем схему brv_productiontask_products если есть
print("\n2. Схема brv_productiontask_products:")
query2 = """
SELECT column_name, data_type 
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_productiontask_products'
ORDER BY ordinal_position
"""
for row in client.query(query2).result():
    print(f"  {row.column_name}: {row.data_type}")

# 3. Пример данных из brv_productiontask_products
print("\n3. Пример данных brv_productiontask_products (3 строки):")
query3 = """
SELECT * FROM `moysklad-cloudreports.MoiSklad.brv_productiontask_products`
LIMIT 3
"""
for row in client.query(query3).result():
    print(dict(row))

# 4. Проверяем как связать completion с task через assortment
print("\n4. Пример: найти completion для конкретного assortment:")
query4 = """
SELECT 
    cp.entity_id as completion_id,
    cp.producedQuantity,
    cp.assortment,
    tp.entity_id as task_id,
    tp.quantity as planned_quantity
FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion_products` cp
JOIN `moysklad-cloudreports.MoiSklad.brv_productiontask_products` tp
  ON cp.assortment = tp.assortment
LIMIT 5
"""
try:
    for row in client.query(query4).result():
        print(dict(row))
except Exception as e:
    print(f"  Ошибка: {e}")

print("\nГотово!")
