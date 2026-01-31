"""
Получение данных эффективности производства модели 103 Эмаль
Экспорт в JSON для дашборда
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/model_103_dashboard/data")

def get_client():
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery"]
    )
    return bigquery.Client(credentials=credentials, project=PROJECT_ID)

def save_json(filename, data):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_DIR / filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    print(f"✅ Saved {filename}")


def fetch_model_103_tasks(client, days=30):
    """Получить производственные задания модели 103 Эмаль"""
    print("📋 Загрузка заданий модели 103...")
    
    # Corrected query: applicable is BOOL
    query = f"""
    SELECT id, name, moment, applicable
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
    WHERE applicable = TRUE
      AND (
        (LOWER(name) LIKE '%103%' AND LOWER(name) LIKE '%эмаль%')
        OR LOWER(name) LIKE '%полотно 103%'
      )
      AND moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {days} DAY)
    ORDER BY moment DESC
    LIMIT 500
    """
    
    results = list(client.query(query).result())
    
    tasks = []
    for row in results:
        name = row.name or ''
        size = None
        for s in ['900', '800', '700', '600', '400']:
            if s in name:
                size = s
                break
        door_type = 'стекло' if 'стекл' in name.lower() else 'глухое'
        
        tasks.append({
            'id': row.id,
            'name': row.name,
            'date': str(row.moment)[:10] if row.moment else '',
            'moment': str(row.moment),
            'state': 'В работе',
            'size': size,
            'type': door_type
        })
    
    print(f"   Найдено {len(tasks)} заданий")
    return tasks


def fetch_stage_completions(client, days=30):
    """Получить выполнения этапов"""
    print("🔧 Загрузка выполнений этапов...")
    
    # Corrected query: escape sum, applicable=TRUE
    query = f"""
    SELECT id, name, moment, `sum`
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion`
    WHERE applicable = TRUE
      AND moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {days} DAY)
    ORDER BY moment DESC
    LIMIT 1000
    """
    
    results = list(client.query(query).result())
    
    completions = []
    for row in results:
        import re
        stage_code = None
        match = re.search(r'^(\d{4})', row.name or '')
        if match:
            stage_code = match.group(1)
        
        completions.append({
            'id': row.id,
            'name': row.name,
            'date': str(row.moment)[:10] if row.moment else '',
            'stage_code': stage_code,
            'sum': float(row.sum) if row.sum else 0
        })
    
    print(f"   Найдено {len(completions)} выполнений")
    return completions


def fetch_daily_stats_by_stage(client, days=30):
    """Ежедневная статистика по станкам"""
    print("📊 Расчёт ежедневной статистики...")
    
    # Corrected query: escape sum, applicable=TRUE
    query = f"""
    SELECT 
        DATE(moment) as day,
        REGEXP_EXTRACT(name, r'^(\\d{{4}})') as stage_code,
        COUNT(*) as completions,
        SUM(SAFE_CAST(`sum` AS FLOAT64)) as total_sum
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion`
    WHERE applicable = TRUE
      AND moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {days} DAY)
    GROUP BY day, stage_code
    HAVING stage_code IS NOT NULL
    ORDER BY day DESC, completions DESC
    """
    
    results = list(client.query(query).result())
    
    daily_stats = defaultdict(list)
    for row in results:
        daily_stats[str(row.day)].append({
            'stage_name': f'Станок {row.stage_code}',
            'stage_code': row.stage_code,
            'completions': row.completions,
            'total_sum': float(row.total_sum) if row.total_sum else 0
        })
    
    print(f"   Данные за {len(daily_stats)} дней")
    return dict(daily_stats)


def fetch_losses(client, days=30):
    """Получить документы списания (брак)"""
    print("❌ Загрузка данных о браке/списаниях...")
    
    # Corrected query: escape sum, applicable=TRUE
    query = f"""
    SELECT id, name, moment, `sum`, description
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_loss`
    WHERE applicable = TRUE
      AND moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {days} DAY)
    ORDER BY moment DESC
    LIMIT 100
    """
    
    try:
        results = list(client.query(query).result())
        
        losses = []
        for row in results:
            losses.append({
                'id': row.id,
                'name': row.name,
                'date': str(row.moment)[:10] if row.moment else '',
                'sum': float(row.sum) if row.sum else 0,
                'description': row.description
            })
        
        print(f"   Найдено {len(losses)} списаний")
        return losses
    except Exception as e:
        print(f"   Ошибка: {e}")
        return []


def fetch_processing_plans_103(client):
    """Получить техкарты модели 103"""
    print("📋 Загрузка техкарт модели 103...")
    
    query = f"""
    SELECT id, name, pathName, cost, materials
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_processingplan`
    WHERE (LOWER(name) LIKE '%103%' OR LOWER(pathName) LIKE '%103%')
      AND COALESCE(archived, 'false') != 'true'
    ORDER BY name
    LIMIT 50
    """
    
    results = list(client.query(query).result())
    
    plans = []
    for row in results:
        materials = []
        if row.materials:
            try:
                mats = json.loads(row.materials) if isinstance(row.materials, str) else row.materials
                for m in (mats or []):
                    if isinstance(m, dict):
                        assort = m.get('assortment', {})
                        if isinstance(assort, dict):
                            materials.append({
                                'name': assort.get('name', 'N/A'),
                                'quantity': m.get('quantity', 0)
                            })
            except:
                pass
        
        plans.append({
            'id': row.id,
            'name': row.name,
            'path': row.pathName,
            'cost': float(row.cost) if row.cost else 0,
            'materials': materials[:10]
        })
    
    print(f"   Найдено {len(plans)} техкарт")
    return plans


def main():
    print("="*60)
    print("🏭 ЗАГРУЗКА ДАННЫХ МОДЕЛИ 103 ЭМАЛЬ")
    print(f"   Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*60)
    
    client = get_client()
    
    try:
        tasks = fetch_model_103_tasks(client, days=30)
    except Exception as e:
        print(f"Error fetching tasks: {e}")
        tasks = []
        
    try:
        completions = fetch_stage_completions(client, days=30)
    except Exception as e:
        print(f"Error fetching completions: {e}")
        completions = []
        
    try:
        daily_stats = fetch_daily_stats_by_stage(client, days=30)
    except Exception as e:
        print(f"Error fetching daily stats: {e}")
        daily_stats = {}
        
    try:
        losses = fetch_losses(client, days=30)
    except Exception as e:
        print(f"Error fetching losses: {e}")
        losses = []
        
    try:
        plans = fetch_processing_plans_103(client)
    except Exception as e:
        print(f"Error fetching plans: {e}")
        plans = []
    
    save_json('tasks.json', tasks)
    save_json('completions.json', completions)
    save_json('daily_stats.json', daily_stats)
    save_json('losses.json', losses)
    save_json('plans.json', plans)
    
    metadata = {
        'generated_at': datetime.now().isoformat(),
        'tasks_count': len(tasks),
        'completions_count': len(completions),
        'losses_count': len(losses),
        'plans_count': len(plans),
        'days_covered': 30
    }
    save_json('metadata.json', metadata)
    
    print("\n" + "="*60)
    print("✅ ДАННЫЕ СОХРАНЕНЫ В:", OUTPUT_DIR)
    print("="*60)


if __name__ == "__main__":
    main()
