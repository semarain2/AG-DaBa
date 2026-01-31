"""
Копирование данных из CloudReports VIEW в собственные таблицы
=============================================================
Этап 1: Создание датасета MoiSklad_Sync
Этап 2: Копирование данных из VIEW в таблицы
"""

from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path

# Configuration
PROJECT_ID = "moysklad-cloudreports"
SOURCE_DATASET = "MoiSklad"  # CloudReports VIEWs
TARGET_DATASET = "MoiSklad_Sync"  # Наш новый датасет
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

# Таблицы для копирования (VIEW → TABLE)
TABLES_TO_COPY = [
    "brv_product",
    "brv_variant",
    "brv_productfolder",
    "brv_counterparty",
    "brv_organization",
    "brv_store",
    "brv_employee",
    "brv_customerorder",
    "brv_customerorder_positions",
    "brv_demand",
    "brv_demand_positions",
    "brv_supply",
    "brv_supply_positions",
    "brv_paymentin",
    "brv_paymentout",
    "brv_move",
    "brv_move_positions",
    "brv_enter",
    "brv_enter_positions",
    "brv_loss",
    "brv_loss_positions",
    "brv_processing",
    "brv_processing_materials",
    "brv_processing_products",
    "brv_processingorder",
    "brv_processingorder_positions",
    "brv_processingplan",
    "brv_productiontask",
    "brv_productiontask_products",
    # Report tables
    "rpt_prodazhi",
]


def get_client():
    """Создание BigQuery клиента"""
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    return bigquery.Client(project=PROJECT_ID, credentials=creds)


def create_dataset(client):
    """Этап 1: Создание датасета MoiSklad_Sync"""
    dataset_id = f"{PROJECT_ID}.{TARGET_DATASET}"
    
    dataset = bigquery.Dataset(dataset_id)
    dataset.location = "US"
    dataset.description = "Синхронизация данных МойСклад (независимо от CloudReports)"
    
    try:
        client.create_dataset(dataset, exists_ok=True)
        print(f"✅ Датасет {TARGET_DATASET} создан (или уже существует)")
        return True
    except Exception as e:
        print(f"❌ Ошибка создания датасета: {e}")
        return False


def copy_table(client, table_name: str):
    """Копирование одной таблицы из VIEW в TABLE"""
    source = f"{PROJECT_ID}.{SOURCE_DATASET}.{table_name}"
    target = f"{PROJECT_ID}.{TARGET_DATASET}.{table_name}"
    
    # Проверяем существование source
    try:
        client.get_table(source)
    except Exception:
        print(f"  ⏭️  {table_name} - не найдена в источнике, пропуск")
        return False
    
    # Копируем данные через SELECT * INTO
    query = f"""
    CREATE OR REPLACE TABLE `{target}` AS
    SELECT * FROM `{source}`
    """
    
    try:
        job = client.query(query)
        result = job.result()
        
        # Получаем количество строк
        dest_table = client.get_table(target)
        print(f"  ✅ {table_name}: {dest_table.num_rows:,} записей")
        return True
    except Exception as e:
        print(f"  ❌ {table_name}: {e}")
        return False


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║  КОПИРОВАНИЕ ДАННЫХ ИЗ CLOUDREPORTS В СОБСТВЕННЫЙ ДАТАСЕТ    ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    client = get_client()
    
    # Этап 1: Создание датасета
    print("="*60)
    print("ЭТАП 1: Создание датасета")
    print("="*60)
    
    if not create_dataset(client):
        print("Не удалось создать датасет, выход.")
        return
    
    # Этап 2: Копирование таблиц
    print("\n" + "="*60)
    print("ЭТАП 2: Копирование таблиц из VIEW в TABLE")
    print("="*60 + "\n")
    
    success = 0
    failed = 0
    
    for table_name in TABLES_TO_COPY:
        if copy_table(client, table_name):
            success += 1
        else:
            failed += 1
    
    # Итоги
    print("\n" + "="*60)
    print("ИТОГИ")
    print("="*60)
    print(f"✅ Успешно скопировано: {success} таблиц")
    print(f"❌ Ошибок: {failed}")
    print(f"\nТеперь данные в: {PROJECT_ID}.{TARGET_DATASET}")
    print("="*60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nНажмите Enter для выхода...")
