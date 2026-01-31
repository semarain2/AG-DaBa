"""Check available stock tables in BigQuery"""
from google.cloud import bigquery
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file('moysklad-cloudreports-8efe83c5bf94.json')
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

# Check different stock-related tables
tables = [
    'brv_stock_all',
    'brv_stock_all_bystore',
    'brv_stock_bystore',
    'ostatok',
    'dvizheniya_tovarov'
]

for table in tables:
    try:
        q = f"SELECT COUNT(*) as cnt FROM `moysklad-cloudreports.MoiSklad.{table}`"
        result = list(client.query(q).result())[0]
        print(f"{table}: {result.cnt} rows")
    except Exception as e:
        print(f"{table}: ERROR - {e}")

# Check sample from dvizheniya_tovarov (товарные движения)
print("\n=== Sample from dvizheniya_tovarov ===")
q = """SELECT data_documenta, naimenovanie_tovara, naimenovanie_sklada, kolichestvo, gruppa1
       FROM `moysklad-cloudreports.MoiSklad.dvizheniya_tovarov` 
       WHERE gruppa1 = '5 Готовая продукция' LIMIT 5"""
for r in client.query(q).result():
    print(f"{r.data_documenta} | {r.naimenovanie_tovara[:40]} | {r.kolichestvo}")

# Check sample from ostatok
print("\n=== Sample from ostatok ===")
q = """SELECT * FROM `moysklad-cloudreports.MoiSklad.ostatok` LIMIT 5"""
for r in client.query(q).result():
    print(dict(r))
