"""
Глубокое исследование техпроцессов по моделям дверей
Цель: понять связи модель -> техкарта -> этапы производства
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from collections import defaultdict

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")

def get_client():
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery.readonly"]
    )
    return bigquery.Client(credentials=credentials, project=PROJECT_ID)


def parse_json(field):
    if not field:
        return None
    if isinstance(field, (dict, list)):
        return field
    try:
        return json.loads(field)
    except:
        return None


def extract_id(href):
    if not href:
        return None
    if '/' in href:
        return href.rstrip('/').split('/')[-1]
    return href


def explore_products_with_plans(client):
    """
    Найти все продукты (модели дверей) и их связь с техкартами
    """
    print("\n" + "="*70)
    print("1. ПРОДУКТЫ И ИХ ТЕХКАРТЫ")
    print("="*70)
    
    # Получаем техкарты с продуктами
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan`
        GROUP BY id
    )
    SELECT 
        p.id as plan_id,
        p.name as plan_name,
        p.pathName,
        p.products,
        p.materials
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan` p
    INNER JOIN latest l ON p.id = l.id AND p.event_moment = l.max_moment
    WHERE COALESCE(p.archived, 'false') != 'true'
    ORDER BY p.name
    LIMIT 100
    """
    
    result = client.query(query).result()
    
    plan_to_product = {}
    product_to_plans = defaultdict(list)
    
    for row in result:
        products = parse_json(row.products) or []
        product_names = []
        
        if isinstance(products, list):
            for prod in products:
                if isinstance(prod, dict):
                    assortment = prod.get('assortment', {})
                    if isinstance(assortment, dict):
                        name = assortment.get('name', '')
                        prod_id = extract_id(assortment.get('meta', {}).get('href'))
                        if name:
                            product_names.append(name)
                            product_to_plans[name].append({
                                'plan_id': row.plan_id,
                                'plan_name': row.plan_name,
                                'pathName': row.pathName
                            })
        
        plan_to_product[row.plan_id] = {
            'name': row.plan_name,
            'pathName': row.pathName,
            'products': product_names
        }
        
        print(f"\n📋 Техкарта: {row.plan_name}")
        print(f"   Путь: {row.pathName}")
        print(f"   Продукты: {', '.join(product_names[:5]) if product_names else 'Нет'}")
    
    return plan_to_product, dict(product_to_plans)


def explore_plan_stages(client):
    """
    Получить этапы для каждой техкарты
    """
    print("\n" + "="*70)
    print("2. ЭТАПЫ ТЕХКАРТ (brv_processingplan_stages)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT entity_id, id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages`
        GROUP BY entity_id, id
    )
    SELECT 
        s.entity_id as plan_id,
        s.id as stage_id,
        s.processingProcessPosition,
        s.cost,
        s.labourCost,
        s.standardHour
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages` s
    INNER JOIN latest l ON s.entity_id = l.entity_id AND s.id = l.id AND s.event_moment = l.max_moment
    """
    
    result = client.query(query).result()
    
    plan_stages = defaultdict(list)
    
    for row in result:
        position = parse_json(row.processingProcessPosition) or {}
        
        stage_name = None
        stage_id = None
        
        if isinstance(position, dict):
            # Может быть вложенная структура
            ps = position.get('processingstage', {})
            if isinstance(ps, dict):
                stage_name = ps.get('name')
                stage_id = extract_id(ps.get('meta', {}).get('href'))
        
        plan_stages[row.plan_id].append({
            'stage_id': stage_id,
            'stage_name': stage_name,
            'cost': row.cost,
            'labourCost': row.labourCost,
            'standardHour': row.standardHour,
            'raw_position': str(position)[:200]
        })
    
    print(f"\nНайдено этапов для {len(plan_stages)} техкарт")
    for plan_id, stages in list(plan_stages.items())[:5]:
        print(f"\n  План {plan_id[:8]}...: {len(stages)} этапов")
        for st in stages[:3]:
            print(f"    - {st['stage_name'] or 'Без имени'} (cost: {st['cost']})")
    
    return dict(plan_stages)


def explore_processing_processes(client):
    """
    Производственные процессы - маршруты между этапами
    """
    print("\n" + "="*70)
    print("3. ПРОИЗВОДСТВЕННЫЕ ПРОЦЕССЫ (brv_processingprocess)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess`
        GROUP BY id
    )
    SELECT 
        p.id,
        p.name,
        p.positions
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess` p
    INNER JOIN latest l ON p.id = l.id AND p.event_moment = l.max_moment
    WHERE COALESCE(p.archived, 'false') != 'true'
    """
    
    result = client.query(query).result()
    processes = []
    
    for row in result:
        positions = parse_json(row.positions) or []
        
        print(f"\n🔧 Процесс: {row.name}")
        print(f"   ID: {row.id}")
        print(f"   Позиций: {len(positions) if isinstance(positions, list) else 'N/A'}")
        
        processes.append({
            'id': row.id,
            'name': row.name,
            'positions_count': len(positions) if isinstance(positions, list) else 0
        })
    
    return processes


def explore_process_positions(client):
    """
    Позиции процессов - связи между этапами
    """
    print("\n" + "="*70)
    print("4. ПОЗИЦИИ ПРОЦЕССОВ (brv_processingprocess_positions)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT entity_id, id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess_positions`
        GROUP BY entity_id, id
    )
    SELECT 
        p.entity_id as process_id,
        p.id as position_id,
        p.processingstage,
        p.nextPositions
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingprocess_positions` p
    INNER JOIN latest l ON p.entity_id = l.entity_id AND p.id = l.id AND p.event_moment = l.max_moment
    LIMIT 50
    """
    
    result = client.query(query).result()
    
    position_data = []
    for row in result:
        stage = parse_json(row.processingstage) or {}
        next_pos = parse_json(row.nextPositions) or []
        
        stage_name = None
        if isinstance(stage, dict):
            stage_name = stage.get('name')
        
        print(f"\n   Позиция: {row.position_id[:8]}...")
        print(f"   Этап: {stage_name or str(stage)[:100]}")
        print(f"   Следующие: {len(next_pos) if isinstance(next_pos, list) else 'N/A'}")
        
        position_data.append({
            'process_id': row.process_id,
            'position_id': row.position_id,
            'stage_name': stage_name,
            'next_count': len(next_pos) if isinstance(next_pos, list) else 0
        })
    
    return position_data


def explore_stages_list(client):
    """
    Полный список этапов производства (станков)
    """
    print("\n" + "="*70)
    print("5. ВСЕ ЭТАПЫ ПРОИЗВОДСТВА / СТАНКИ (brv_processingstage)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage`
        GROUP BY id
    )
    SELECT 
        s.id,
        s.name,
        s.externalCode
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` s
    INNER JOIN latest l ON s.id = l.id AND s.event_moment = l.max_moment
    WHERE COALESCE(s.archived, 'false') != 'true'
    ORDER BY s.name
    """
    
    result = client.query(query).result()
    stages = []
    
    for row in result:
        print(f"   ⚙️ {row.name} (code: {row.externalCode})")
        stages.append({
            'id': row.id,
            'name': row.name,
            'externalCode': row.externalCode
        })
    
    print(f"\nВсего станков/этапов: {len(stages)}")
    return stages


def main():
    print("="*70)
    print("🔍 ГЛУБОКОЕ ИССЛЕДОВАНИЕ ТЕХПРОЦЕССОВ ПО МОДЕЛЯМ")
    print("="*70)
    
    client = get_client()
    
    # 1. Продукты и их техкарты
    plan_to_product, product_to_plans = explore_products_with_plans(client)
    
    # 2. Этапы техкарт
    plan_stages = explore_plan_stages(client)
    
    # 3. Производственные процессы
    processes = explore_processing_processes(client)
    
    # 4. Позиции процессов
    positions = explore_process_positions(client)
    
    # 5. Список станков
    stages = explore_stages_list(client)
    
    # Сводка
    print("\n" + "="*70)
    print("📊 СВОДКА")
    print("="*70)
    print(f"   Техкарт: {len(plan_to_product)}")
    print(f"   Уникальных продуктов с техкартами: {len(product_to_plans)}")
    print(f"   Производственных процессов: {len(processes)}")
    print(f"   Станков/этапов: {len(stages)}")
    
    # Сохраняем результаты
    output = {
        'plan_to_product': plan_to_product,
        'product_to_plans': product_to_plans,
        'plan_stages': plan_stages,
        'processes': processes,
        'stages': stages
    }
    
    output_file = Path("e:/AG/Big Query Da analytic/production_dashboard/data/tech_processes_analysis.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n✅ Результаты сохранены в: {output_file}")


if __name__ == "__main__":
    main()
