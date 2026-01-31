"""
Проверяем схему таблиц
"""
from google.cloud import bigquery
from google.oauth2 import service_account

credentials = service_account.Credentials.from_service_account_file(
    "e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json",
    scopes=["https://www.googleapis.com/auth/bigquery"]
)
client = bigquery.Client(credentials=credentials, project="moysklad-cloudreports")

# Схема brv_processingplan
print("brv_processingplan колонки:")
query = """
SELECT column_name FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_processingplan'
"""
for row in client.query(query).result():
    print(f"  {row.column_name}")

# Схема brv_productionrow  
print("\nbrv_productionrow колонки:")
query2 = """
SELECT column_name FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_productionrow'
"""
for row in client.query(query2).result():
    print(f"  {row.column_name}")

# Пример productionrow с processingStage
print("\nПример productionrow:")
query3 = """
SELECT id, name, processingStage, orderingPosition
FROM `moysklad-cloudreports.MoiSklad.brv_productionrow`
LIMIT 3
"""
for row in client.query(query3).result():
    print(dict(row))
