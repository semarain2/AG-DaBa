from google.cloud import bigquery
from google.oauth2 import service_account
import json
from datetime import datetime

# Setup
creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)
dataset = "MoiSklad_Sync"

tables_to_check = {
    "Техкарты (brv_processingplan)": "brv_processingplan",
    "Заказы на производство (brv_processingorder)": "brv_processingorder",
    "Техоперации/Процессы (brv_processingprocess)": "brv_processingprocess",
    "Производственные задания (brv_productiontask)": "brv_productiontask",
    "Выполнение этапов (brv_productionstagecompletion)": "brv_productionstagecompletion",
    "Этапы/Станки (brv_processingstage)": "brv_processingstage"
}

output_file = "e:/AG/Big Query Da analytic/production_samples.md"

with open(output_file, "w", encoding="utf-8") as f:
    f.write("# Образцы данных из производственных таблиц\n\n")
    f.write(f"Дата проверки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

    for title, table_name in tables_to_check.items():
        print(f"Sampling {table_name}...")
        f.write(f"## {title}\n")
        f.write(f"Таблица: `{dataset}.{table_name}`\n\n")
        
        query = f"""
        SELECT * except(meta)
        FROM `moysklad-cloudreports.{dataset}.{table_name}`
        LIMIT 5
        """
        
        try:
            df = client.query(query).to_dataframe()
            if df.empty:
                f.write("_Таблица пуста_\n\n")
            else:
                # Convert to markdown manually or use to_markdown if available, 
                # but to be safe lets just formatting columns we care about or raw dict
                f.write(df.head(5).to_markdown(index=False))
                f.write("\n\n")
        except Exception as e:
            f.write(f"Ошибка при чтении: {e}\n\n")

print(f"Done. Results saved to {output_file}")
