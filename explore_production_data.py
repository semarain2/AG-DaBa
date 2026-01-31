"""
Исследование структуры производственных данных в BigQuery
Цель: понять связи между моделями дверей, процессами и заданиями
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")

def get_client():
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery.readonly"]
    )
    return bigquery.Client(credentials=credentials, project=PROJECT_ID)


def explore_production_tasks(client):
    """Исследовать структуру производственных заданий"""
    print("\n" + "="*60)
    print("1. ПРОИЗВОДСТВЕННЫЕ ЗАДАНИЯ (brv_productiontask)")
    print("="*60)
    
    query = f"""
    SELECT 
        t.id,
        t.name,
        t.moment,
        t.state,
        t.productionStart,
        t.deliveryPlannedMoment,
        t.productionRows,
        t.products,
        t.materialsStore,
        t.productsStore
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask` t
    WHERE t.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)
    ORDER BY t.event_moment DESC
    LIMIT 20
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n--- Задание {i+1} ---")
        print(f"ID: {row.id}")
        print(f"Название: {row.name}")
        print(f"Состояние: {row.state}")
        print(f"productionRows: {row.productionRows[:200] if row.productionRows else 'NULL'}...")
        print(f"products: {row.products[:200] if row.products else 'NULL'}...")


def explore_production_task_products(client):
    """Исследовать продукты в заданиях"""
    print("\n" + "="*60)
    print("2. ПРОДУКТЫ В ЗАДАНИЯХ (brv_productiontask_products)")
    print("="*60)
    
    query = f"""
    SELECT 
        p.entity_id as task_id,
        p.id,
        p.assortment,
        p.productionRow,
        p.planQuantity
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products` p
    WHERE p.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)
    ORDER BY p.event_moment DESC
    LIMIT 30
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n--- Продукт в задании {i+1} ---")
        print(f"Task ID: {row.task_id}")
        print(f"Assortment: {row.assortment[:100] if row.assortment else 'NULL'}...")
        print(f"ProductionRow: {row.productionRow[:100] if row.productionRow else 'NULL'}...")
        print(f"PlanQuantity: {row.planQuantity}")


def explore_processing_plans(client):
    """Исследовать техкарты (связь модели с процессом)"""
    print("\n" + "="*60)
    print("3. ТЕХКАРТЫ (brv_processingplan)")
    print("="*60)
    
    query = f"""
    SELECT 
        p.id,
        p.name,
        p.pathName,
        p.cost,
        p.materials,
        p.products
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan` p
    WHERE p.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 180 DAY)
      AND COALESCE(p.archived, 'false') != 'true'
    ORDER BY p.name
    LIMIT 30
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n--- Техкарта {i+1} ---")
        print(f"ID: {row.id}")
        print(f"Название: {row.name}")
        print(f"Путь: {row.pathName}")
        print(f"Materials: {row.materials[:150] if row.materials else 'NULL'}...")
        print(f"Products: {row.products[:150] if row.products else 'NULL'}...")


def explore_processing_plan_stages(client):
    """Исследовать этапы техкарт"""
    print("\n" + "="*60)
    print("4. ЭТАПЫ ТЕХКАРТ (brv_processingplan_stages)")
    print("="*60)
    
    query = f"""
    SELECT 
        s.entity_id as plan_id,
        s.id,
        s.processingProcessPosition,
        s.cost,
        s.labourCost,
        s.standardHour
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages` s
    WHERE s.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 180 DAY)
    LIMIT 30
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n--- Этап техкарты {i+1} ---")
        print(f"Plan ID: {row.plan_id}")
        print(f"ProcessingProcessPosition: {row.processingProcessPosition[:150] if row.processingProcessPosition else 'NULL'}...")
        print(f"Cost: {row.cost}, LabourCost: {row.labourCost}, StandardHour: {row.standardHour}")


def explore_stage_completions(client):
    """Исследовать выполнение этапов"""
    print("\n" + "="*60)
    print("5. ВЫПОЛНЕНИЕ ЭТАПОВ (brv_productionstagecompletion)")
    print("="*60)
    
    query = f"""
    SELECT 
        c.id,
        c.name,
        c.moment,
        c.applicable,
        c.sum
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion` c
    WHERE c.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)
    ORDER BY c.event_moment DESC
    LIMIT 1
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n--- Выполнение этапа {i+1} ---")
        print(f"Keys: {row.keys()}")
        print(f"Row: {row}")


def explore_processing_stages(client):
    """Исследовать станки/этапы производства"""
    print("\n" + "="*60)
    print("6. ЭТАПЫ ПРОИЗВОДСТВА / СТАНКИ (brv_processingstage)")
    print("="*60)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage`
        GROUP BY id
    )
    SELECT 
        s.id,
        s.name,
        s.externalCode,
        s.archived,
        s.performers
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` s
    INNER JOIN latest l ON s.id = l.id AND s.event_moment = l.max_moment
    WHERE COALESCE(s.archived, 'false') != 'true'
    ORDER BY s.name
    """
    
    result = client.query(query).result()
    for i, row in enumerate(result):
        print(f"\n{i+1}. {row.name} (ID: {row.id})")
        print(f"   ExternalCode: {row.externalCode}")
        print(f"   Performers: {row.performers[:100] if row.performers else 'NULL'}...")


def count_tables(client):
    """Подсчёт записей в ключевых таблицах"""
    print("\n" + "="*60)
    print("СТАТИСТИКА ПО ТАБЛИЦАМ")
    print("="*60)
    
    tables = [
        'brv_processingstage',
        'brv_processingprocess',
        'brv_processingprocess_positions',
        'brv_processingplan',
        'brv_processingplan_stages',
        'brv_processingorder',
        'brv_productiontask',
        'brv_productiontask_products',
        'brv_productionstagecompletion',
        'brv_productionstagecompletion_materials',
        'brv_productionstagecompletion_products'
    ]
    
    for table in tables:
        query = f"SELECT COUNT(*) as cnt FROM `{PROJECT_ID}.{DATASET_ID}.{table}`"
        try:
            result = list(client.query(query).result())
            count = result[0].cnt if result else 0
            print(f"{table}: {count:,} записей")
        except Exception as e:
            print(f"{table}: ОШИБКА - {e}")


def main():
    print("="*60)
    print("ИССЛЕДОВАНИЕ ПРОИЗВОДСТВЕННЫХ ДАННЫХ")
    print("="*60)
    
    client = get_client()
    
    # Статистика по таблицам
    count_tables(client)
    
    # Детальный анализ
    explore_processing_stages(client)
    explore_production_tasks(client)
    explore_production_task_products(client)
    explore_processing_plans(client)
    explore_processing_plan_stages(client)
    explore_stage_completions(client)
    
    print("\n" + "="*60)
    print("ИССЛЕДОВАНИЕ ЗАВЕРШЕНО")
    print("="*60)


if __name__ == "__main__":
    main()
