"""
Тестовый скрипт для проверки подключения к BigQuery
"""
import sys
print("Python version:", sys.version)

try:
    print("1. Importing google.cloud.bigquery...")
    from google.cloud import bigquery
    print("   OK")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

try:
    print("2. Importing google.oauth2...")
    from google.oauth2 import service_account
    print("   OK")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

try:
    print("3. Loading credentials...")
    credentials = service_account.Credentials.from_service_account_file(
        "e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json",
        scopes=["https://www.googleapis.com/auth/bigquery"]  # Full access
    )
    print("   OK")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

try:
    print("4. Creating BigQuery client...")
    client = bigquery.Client(credentials=credentials, project="moysklad-cloudreports")
    print("   OK")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

try:
    print("5. Running test query...")
    query = "SELECT 1 as test"
    result = client.query(query).result()
    for row in result:
        print(f"   Query result: {row.test}")
    print("   OK - BigQuery connection works!")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

print("\n✅ All tests passed! BigQuery connection is working.")
input("Press Enter to exit...")
