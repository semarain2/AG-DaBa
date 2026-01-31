"""
Проверить схему таблицы brv_productionstagecompletion
"""
from google.cloud import bigquery
from google.oauth2 import service_account

credentials = service_account.Credentials.from_service_account_file(
    "e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json",
    scopes=["https://www.googleapis.com/auth/bigquery"]
)
client = bigquery.Client(credentials=credentials, project="moysklad-cloudreports")

# Получить схему таблицы
query = """
SELECT column_name, data_type 
FROM `moysklad-cloudreports.MoiSklad.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'brv_productionstagecompletion'
ORDER BY ordinal_position
"""

print("Схема таблицы brv_productionstagecompletion:")
print("=" * 50)
result = client.query(query).result()
for row in result:
    print(f"  {row.column_name}: {row.data_type}")

# Также покажем несколько строк данных
print("\n\nПример данных (первые 5 строк):")
print("=" * 50)
query2 = """
SELECT * FROM `moysklad-cloudreports.MoiSklad.brv_productionstagecompletion`
LIMIT 5
"""
result2 = client.query(query2).result()
for row in result2:
    print(dict(row))
