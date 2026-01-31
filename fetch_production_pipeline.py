"""
Fetch detailed production pipeline data from BigQuery
Улучшенная версия с детальной информацией о заданиях и моделях дверей

Project: moysklad-cloudreports
Dataset: MoiSklad
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import re
import logging
import sys

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/production_dashboard/data")
LOG_FILE = Path("e:/AG/Big Query Da analytic/production_pipeline.log")

# Setup logging to file and console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8', mode='w'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def get_client():
    """Create authenticated BigQuery client"""
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery"]  # Full access scope
    )
    return bigquery.Client(credentials=credentials, project=PROJECT_ID)


def save_json(filename, data):
    """Save data to JSON file"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Saving {filename}...")
    with open(OUTPUT_DIR / filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    logger.info(f"✅ Saved {filename}")


def extract_id_from_href(href):
    """Извлечь ID из href ссылки МойСклад"""
    if not href:
        return None
    # Формат: https://api.moysklad.ru/api/remap/1.2/entity/XXX/UUID
    if '/' in href:
        return href.rstrip('/').split('/')[-1]
    return href


def parse_json_field(field):
    """Безопасно распарсить JSON поле"""
    if not field:
        return None
    if isinstance(field, (dict, list)):
        return field
    try:
        return json.loads(field)
    except:
        return None


def fetch_task_states(client):
    """
    Получить справочник статусов производственных заданий
    """
    logger.info("📋 Загрузка справочника статусов заданий...")
    
    # Пробуем получить статусы из таблицы state или metadata
    query = f"""
    SELECT DISTINCT 
        JSON_EXTRACT_SCALAR(state, '$.meta.href') as state_href,
        JSON_EXTRACT_SCALAR(state, '$.name') as state_name,
        JSON_EXTRACT_SCALAR(state, '$.color') as state_color
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
    WHERE state IS NOT NULL 
      AND JSON_EXTRACT_SCALAR(state, '$.name') IS NOT NULL
    LIMIT 100
    """
    
    states_dict = {}
    try:
        result = client.query(query).result()
        for row in result:
            if row.state_href and row.state_name:
                # Извлекаем ID из href
                state_id = extract_id_from_href(row.state_href)
                if state_id:
                    states_dict[state_id] = {
                        'name': row.state_name,
                        'color': row.state_color
                    }
        logger.info(f"   Найдено {len(states_dict)} статусов")
    except Exception as e:
        logger.warning(f"   Не удалось загрузить статусы: {e}")
    
    return states_dict


def fetch_processing_stages(client):
    """
    Получить этапы производства (станки) - узлы графа
    """
    logger.info("📊 Загрузка этапов производства (станков)...")
    
    query = f"""
    WITH latest AS (
        SELECT 
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage`
        GROUP BY id
    )
    SELECT 
        s.id,
        s.name,
        s.externalCode,
        s.archived,
        s.allPerformers,
        s.performers
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` s
    INNER JOIN latest l ON s.id = l.id AND s.event_moment = l.max_moment
    WHERE COALESCE(s.archived, 'false') != 'true'
    ORDER BY s.name
    """
    
    result = client.query(query).result()
    stages = []
    for row in result:
        stages.append({
            'id': row.id,
            'name': row.name or 'Без названия',
            'externalCode': row.externalCode,
            'allPerformers': row.allPerformers == 'true',
            'queue': [],  # Будет заполнено позже
            'queueCount': 0
        })
    
    logger.info(f"   Найдено {len(stages)} станков/этапов")
    return stages


def fetch_processing_plans(client):
    """
    Получить техкарты (связь продукта с производственным процессом)
    """
    print("\n📋 Загрузка техкарт...")
    
    query = f"""
    WITH latest AS (
        SELECT 
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan`
        GROUP BY id
    )
    SELECT 
        p.id,
        p.name,
        p.pathName,
        p.cost,
        p.materials,
        p.products
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan` p
    INNER JOIN latest l ON p.id = l.id AND p.event_moment = l.max_moment
    WHERE COALESCE(p.archived, 'false') != 'true'
    """
    
    result = client.query(query).result()
    plans = []
    for row in result:
        # Извлекаем продукты из техкарты
        products = parse_json_field(row.products) or []
        product_ids = []
        for prod in products if isinstance(products, list) else []:
            if isinstance(prod, dict):
                assortment = prod.get('assortment', {})
                if isinstance(assortment, dict):
                    prod_id = extract_id_from_href(assortment.get('meta', {}).get('href'))
                    if prod_id:
                        product_ids.append(prod_id)
        
        plans.append({
            'id': row.id,
            'name': row.name or 'Без названия',
            'pathName': row.pathName,
            'cost': float(row.cost) if row.cost else 0,
            'productIds': product_ids
        })
    
    print(f"   Найдено {len(plans)} техкарт")
    return plans


def fetch_processing_plan_stages(client):
    """
    Получить этапы техкарт (какие станки входят в каждую техкарту)
    """
    print("\n🔗 Загрузка этапов техкарт...")
    
    query = f"""
    WITH latest AS (
        SELECT 
            entity_id,
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages`
        GROUP BY entity_id, id
    )
    SELECT 
        s.entity_id as plan_id,
        s.id,
        s.processingProcessPosition,
        s.cost,
        s.labourCost
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan_stages` s
    INNER JOIN latest l ON s.entity_id = l.entity_id AND s.id = l.id AND s.event_moment = l.max_moment
    """
    
    result = client.query(query).result()
    
    # Группируем по техкарте
    plan_stages = defaultdict(list)
    for row in result:
        position = parse_json_field(row.processingProcessPosition) or {}
        stage_href = None
        if isinstance(position, dict):
            stage_href = position.get('processingstage', {})
            if isinstance(stage_href, dict):
                stage_href = stage_href.get('meta', {}).get('href')
        
        stage_id = extract_id_from_href(stage_href)
        if stage_id:
            plan_stages[row.plan_id].append({
                'stageId': stage_id,
                'cost': float(row.cost) if row.cost else 0
            })
    
    print(f"   Загружено этапов для {len(plan_stages)} техкарт")
    return dict(plan_stages)


def fetch_production_tasks_detailed(client, states_dict=None):
    """
    Получить производственные задания с детальной информацией
    """
    print("\n🔧 Загрузка производственных заданий...")
    
    if states_dict is None:
        states_dict = {}
    
    query = f"""
    WITH latest AS (
        SELECT 
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
        GROUP BY id
    )
    SELECT 
        t.id,
        t.name,
        t.moment,
        t.applicable,
        t.state,
        t.productionStart,
        t.deliveryPlannedMoment,
        t.productionRows,
        t.products
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask` t
    INNER JOIN latest l ON t.id = l.id AND t.event_moment = l.max_moment
    WHERE t.applicable = 'true'
    ORDER BY t.moment DESC
    LIMIT 1000
    """
    
    result = client.query(query).result()
    tasks = []
    
    for row in result:
        # Парсим состояние - объект МойСклад с meta.href и name
        state_name = 'Неизвестно'
        state_color = None
        state_id = None
        
        if row.state:
            state_data = parse_json_field(row.state)
            if isinstance(state_data, dict):
                # Структура МойСклад: {"meta": {"href": "..."}, "name": "выполнено", "color": 12345}
                state_name = state_data.get('name', '')
                state_color = state_data.get('color')
                
                # Если name пустое - извлекаем ID из href и ищем в справочнике
                if not state_name:
                    meta = state_data.get('meta', {})
                    if isinstance(meta, dict):
                        href = meta.get('href', '')
                        if href:
                            state_id = extract_id_from_href(href)
                            if state_id and state_id in states_dict:
                                state_info = states_dict[state_id]
                                state_name = state_info.get('name', 'Неизвестно')
                                state_color = state_info.get('color') or state_color
                
                if not state_name:
                    state_name = 'Неизвестно'
            elif isinstance(state_data, str):
                state_name = state_data if state_data else 'Неизвестно'
        
        # Парсим productionRows для получения этапов
        production_rows = parse_json_field(row.productionRows) or []
        current_stages = []
        
        if isinstance(production_rows, list):
            for pr_row in production_rows:
                if isinstance(pr_row, dict):
                    stage_href = pr_row.get('processingProcessPosition', {})
                    if isinstance(stage_href, dict):
                        stage_id = extract_id_from_href(stage_href.get('processingstage', {}).get('meta', {}).get('href'))
                        if stage_id:
                            current_stages.append(stage_id)
        
        # Извлекаем название модели из имени задания
        # Обычно формат: "00001234 Модель 103 Эмаль Белая"
        model_name = row.name or ''
        model_match = re.search(r'(\d{3,4})\s*(.*)', model_name)
        if model_match:
            model_code = model_match.group(1)
        else:
            model_code = model_name[:20]
        
        tasks.append({
            'id': row.id,
            'name': row.name or 'Без названия',
            'modelCode': model_code,
            'moment': row.moment,
            'state': state_name,
            'stateColor': state_color,
            'productionStart': row.productionStart,
            'deliveryPlannedMoment': row.deliveryPlannedMoment,
            'currentStages': current_stages,
            'isActive': state_name not in ['Выполнено', 'Завершено', 'Отменено', 'Закрыто']
        })
    
    print(f"   Найдено {len(tasks)} заданий")
    return tasks


def fetch_stage_completions(client):
    """
    Получить связь заданий с этапами.
    Поскольку колонка processingStage отсутствует, используем альтернативный подход:
    извлекаем код станка из названия задания и связываем со станками.
    """
    print("\n🎯 Построение связей заданий со станками...")
    
    # Получаем все уникальные коды станков из таблицы stages
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage`
        GROUP BY id
    )
    SELECT DISTINCT
        s.id,
        s.name,
        REGEXP_EXTRACT(s.name, r'^(\\d+)') as stage_code
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingstage` s
    INNER JOIN latest l ON s.id = l.id AND s.event_moment = l.max_moment
    WHERE COALESCE(s.archived, 'false') != 'true'
    """
    
    result = client.query(query).result()
    
    # Создаём словарь: код станка -> stage_id
    code_to_stage = {}
    for row in result:
        if row.stage_code:
            # Берём первый станок для каждого кода
            if row.stage_code not in code_to_stage:
                code_to_stage[row.stage_code] = {
                    'stageId': row.id,
                    'stageName': row.name
                }
    
    print(f"   Найдено {len(code_to_stage)} уникальных кодов станков")
    
    # Возвращаем пустой словарь - связь будет через код модели в названии задания
    # Фактическая привязка будет происходить в build_stage_queues по коду станка из названия
    return code_to_stage


def fetch_task_products(client):
    """
    Получить продукты в заданиях
    """
    print("\n📦 Загрузка продуктов в заданиях...")
    
    query = f"""
    WITH latest AS (
        SELECT 
            entity_id,
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products`
        GROUP BY entity_id, id
    )
    SELECT 
        p.entity_id as task_id,
        p.id,
        p.assortment,
        p.productionRow,
        p.planQuantity
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask_products` p
    INNER JOIN latest l ON p.entity_id = l.entity_id AND p.id = l.id AND p.event_moment = l.max_moment
    """
    
    result = client.query(query).result()
    
    # Группируем по заданию
    task_products = defaultdict(list)
    for row in result:
        assortment = parse_json_field(row.assortment) or {}
        product_name = ''
        product_id = None
        
        if isinstance(assortment, dict):
            product_name = assortment.get('name', '')
            product_id = extract_id_from_href(assortment.get('meta', {}).get('href'))
        
        task_products[row.task_id].append({
            'productId': product_id,
            'productName': product_name,
            'quantity': float(row.planQuantity) if row.planQuantity else 0
        })
    
    print(f"   Загружено продуктов для {len(task_products)} заданий")
    return dict(task_products)


def fetch_processing_orders(client):
    """
    Получить заказы на производство
    """
    print("\n📋 Загрузка заказов на производство...")
    
    query = f"""
    WITH latest AS (
        SELECT 
            id,
            MAX(event_moment) as max_moment
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingorder`
        GROUP BY id
    )
    SELECT 
        o.id,
        o.name,
        o.moment,
        o.applicable,
        o.state,
        o.quantity,
        o.deliveryPlannedMoment,
        o.processingPlan
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingorder` o
    INNER JOIN latest l ON o.id = l.id AND o.event_moment = l.max_moment
    WHERE o.applicable = 'true'
    ORDER BY o.moment DESC
    LIMIT 500
    """
    
    result = client.query(query).result()
    orders = []
    
    for row in result:
        state_data = parse_json_field(row.state) or {}
        state_name = state_data.get('name', 'Неизвестно') if isinstance(state_data, dict) else 'Неизвестно'
        
        plan_data = parse_json_field(row.processingPlan) or {}
        plan_id = None
        plan_name = ''
        if isinstance(plan_data, dict):
            plan_id = extract_id_from_href(plan_data.get('meta', {}).get('href'))
            plan_name = plan_data.get('name', '')
        
        orders.append({
            'id': row.id,
            'name': row.name,
            'moment': row.moment,
            'state': state_name,
            'quantity': float(row.quantity) if row.quantity else 0,
            'deliveryPlannedMoment': row.deliveryPlannedMoment,
            'processingPlanId': plan_id,
            'processingPlanName': plan_name
        })
    
    print(f"   Найдено {len(orders)} заказов")
    return orders


def build_stage_queues(stages, tasks, task_products, code_to_stage):
    """
    Построить очереди заданий для каждого станка.
    Связь задания со станком через код в названии (например "8225 шлиф" -> станок 8225)
    """
    print("\n🔨 Построение очередей по станкам...")
    
    # Создаём словарь станков по ID
    stage_dict = {s['id']: s for s in stages}
    assigned_count = 0
    
    # Для каждого активного задания определяем текущий станок
    for task in tasks:
        if not task['isActive']:
            continue
        
        # Получаем продукты задания
        products = task_products.get(task['id'], [])
        product_names = [p['productName'] for p in products[:3]]  # Первые 3
        total_qty = sum(p.get('quantity', 0) for p in products)
        
        task_info = {
            'taskId': task['id'],
            'taskName': task['name'],
            'modelCode': task['modelCode'],
            'state': task['state'],
            'products': product_names,
            'quantity': total_qty or 1,
            'deliveryDate': task['deliveryPlannedMoment'],
            'createdDate': task['moment']
        }
        
        # Извлекаем код станка из названия задания
        # Примеры: "8225 шлиф 2911" -> "8225", "00021 1511 07 8204 Одношпиндельный" -> "8204"
        task_name = task['name'] or ''
        
        # Ищем 4-значный код станка в названии (формат 8XXX)
        import re
        stage_codes = re.findall(r'\b(8\d{3})\b', task_name)
        
        assigned = False
        for code in stage_codes:
            if code in code_to_stage:
                stage_id = code_to_stage[code]['stageId']
                if stage_id in stage_dict:
                    stage_dict[stage_id]['queue'].append(task_info)
                    assigned = True
                    assigned_count += 1
                    break  # Только первый найденный станок
        
        # Fallback на currentStages если есть
        if not assigned and task['currentStages']:
            for stage_id in task['currentStages']:
                if stage_id in stage_dict:
                    stage_dict[stage_id]['queue'].append(task_info)
                    assigned_count += 1
                    break
    
    # Обновляем счётчики
    for stage in stages:
        stage['queueCount'] = len(stage['queue'])
    
    # Сортируем станки по размеру очереди (узкие горлышки первыми)
    stages.sort(key=lambda x: x['queueCount'], reverse=True)
    
    # Фильтруем только станки с очередью
    active_stages = [s for s in stages if s['queueCount'] > 0]
    
    print(f"   Назначено {assigned_count} заданий на станки")
    print(f"   Активных станков с очередями: {len(active_stages)}") 
    return stages


def calculate_detailed_stats(stages, tasks):
    """
    Рассчитать детальную статистику
    """
    print("\n📈 Расчёт статистики...")
    
    total_active = len([t for t in tasks if t['isActive']])
    
    stats = []
    for stage in stages:
        queue_count = stage['queueCount']
        
        # Примерная производительность (можно улучшить с реальными данными)
        avg_per_day = max(10, 30 - queue_count)  # Заглушка
        
        load_percent = (queue_count / max(avg_per_day / 2, 1)) * 100 if avg_per_day > 0 else 0
        load_percent = min(load_percent, 200)
        
        stats.append({
            'stage_id': stage['id'],
            'stage_name': stage['name'],
            'queue_count': queue_count,
            'avg_per_day': round(avg_per_day, 1),
            'load_percent': round(load_percent, 1),
            'is_bottleneck': load_percent > 80
        })
    
    return stats


def main():
    """Main function to fetch all production pipeline data"""
    print("=" * 60)
    print("🏭 ЗАГРУЗКА ДЕТАЛЬНЫХ ДАННЫХ ПРОИЗВОДСТВА")
    print(f"   Project: {PROJECT_ID}")
    print(f"   Dataset: {DATASET_ID}")
    print(f"   Output: {OUTPUT_DIR}")
    print("=" * 60)
    
    client = get_client()
    
    # 1. Станки/этапы
    stages = fetch_processing_stages(client)
    
    # 2. Техкарты
    plans = fetch_processing_plans(client)
    save_json('plans.json', plans)
    
    # 3. Этапы техкарт
    plan_stages = fetch_processing_plan_stages(client)
    save_json('plan_stages.json', plan_stages)
    
    # 4. Справочник статусов заданий
    states_dict = fetch_task_states(client)
    
    # 5. Производственные задания
    tasks = fetch_production_tasks_detailed(client, states_dict)
    
    # 5. Продукты в заданиях
    task_products = fetch_task_products(client)
    save_json('task_products.json', task_products)
    
    # 5.5 Получаем выполнение этапов (какое задание на каком станке)
    task_stage_map = fetch_stage_completions(client)
    
    # 6. Заказы на производство
    orders = fetch_processing_orders(client)
    save_json('orders.json', orders)
    
    # 7. Построение очередей по станкам (используем task_stage_map)
    stages = build_stage_queues(stages, tasks, task_products, task_stage_map)
    save_json('stages.json', stages)
    
    # 8. Сохраняем задания
    save_json('tasks.json', tasks)
    
    # 9. Статистика
    stats = calculate_detailed_stats(stages, tasks)
    save_json('stats.json', stats)
    
    # 10. Метаданные
    metadata = {
        'generated_at': datetime.now().isoformat(),
        'stages_count': len(stages),
        'tasks_count': len(tasks),
        'active_tasks': len([t for t in tasks if t['isActive']]),
        'orders_count': len(orders),
        'plans_count': len(plans)
    }
    save_json('metadata.json', metadata)
    
    # Пустые потоки (заглушка, нужна дополнительная логика)
    save_json('flows.json', {'processes': [], 'flows': []})
    
    print("\n" + "=" * 60)
    print("✅ ГОТОВО! Все данные сохранены в:", OUTPUT_DIR)
    print("=" * 60)


if __name__ == "__main__":
    main()
