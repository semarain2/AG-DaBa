"""
Анализ производственных данных модели 103 Эмаль
Цель: Исследовать структуру техкарт, этапов, материалов и потерь
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime, timedelta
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


def analyze_model_103(client):
    """1. Найти все техкарты и продукты модели 103 Эмаль"""
    print("="*70)
    print("1. ТЕХКАРТЫ МОДЕЛИ 103 ЭМАЛЬ")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_m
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
    INNER JOIN latest l ON p.id = l.id AND p.event_moment = l.max_m
    WHERE LOWER(p.name) LIKE '%103%' 
      AND (LOWER(p.name) LIKE '%эмаль%' OR LOWER(p.pathName) LIKE '%эмаль%')
      AND COALESCE(p.archived, 'false') != 'true'
    ORDER BY p.name
    LIMIT 30
    """
    
    results = list(client.query(query).result())
    print(f"Найдено {len(results)} техкарт")
    
    for row in results:
        print(f"\n  📋 {row.name}")
        print(f"     Путь: {row.pathName}")
        print(f"     Стоимость: {row.cost}")
        
        # Parse materials
        if row.materials:
            try:
                materials = json.loads(row.materials) if isinstance(row.materials, str) else row.materials
                if materials:
                    print(f"     Материалы ({len(materials)} шт):")
                    for m in materials[:3]:
                        if isinstance(m, dict):
                            assort = m.get('assortment', {})
                            if isinstance(assort, dict):
                                mat_name = assort.get('name', 'N/A')
                                qty = m.get('quantity', 0)
                                print(f"       - {mat_name}: {qty}")
            except:
                pass
    
    return results


def analyze_production_tasks(client):
    """2. Найти производственные задания для модели 103"""
    print("\n" + "="*70)
    print("2. ПРОИЗВОДСТВЕННЫЕ ЗАДАНИЯ МОДЕЛИ 103 (последние 30 дней)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_m
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask`
        GROUP BY id
    )
    SELECT 
        t.id,
        t.name,
        t.moment,
        JSON_EXTRACT_SCALAR(t.state, '$.name') as state_name,
        t.productionRows
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask` t
    INNER JOIN latest l ON t.id = l.id AND t.event_moment = l.max_m
    WHERE t.applicable = 'true'
      AND (LOWER(t.name) LIKE '%103%' AND LOWER(t.name) LIKE '%эмаль%')
      AND t.moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
    ORDER BY t.moment DESC
    LIMIT 20
    """
    
    results = list(client.query(query).result())
    print(f"Найдено {len(results)} заданий")
    
    # Group by state
    by_state = defaultdict(int)
    for row in results:
        state = row.state_name or 'Неизвестно'
        by_state[state] += 1
        
    print("\nПо статусам:")
    for state, count in sorted(by_state.items(), key=lambda x: -x[1]):
        print(f"  {state}: {count}")
    
    # Show recent tasks
    print("\nПоследние задания:")
    for row in results[:5]:
        moment_str = str(row.moment)[:10] if row.moment else 'N/A'
        print(f"  {moment_str} | {row.name[:50]} | {row.state_name}")
    
    return results


def analyze_stage_completions(client):
    """3. Найти выполнения этапов с расходом материалов"""
    print("\n" + "="*70)
    print("3. ВЫПОЛНЕНИЕ ЭТАПОВ С РАСХОДОМ МАТЕРИАЛОВ (последние 7 дней)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_m
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion`
        GROUP BY id
    )
    SELECT 
        c.id,
        c.name,
        c.moment,
        c.sum
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion` c
    INNER JOIN latest l ON c.id = l.id AND c.event_moment = l.max_m
    WHERE c.applicable = 'true'
      AND (LOWER(c.name) LIKE '%103%' OR LOWER(c.name) LIKE '%эмаль%')
      AND c.moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    ORDER BY c.moment DESC
    LIMIT 20
    """
    
    results = list(client.query(query).result())
    print(f"Найдено {len(results)} выполнений этапов")
    
    for row in results[:5]:
        moment_str = str(row.moment)[:10] if row.moment else 'N/A'
        print(f"  {moment_str} | {row.name[:50]} | Сумма: {row.sum}")
    
    return results


def analyze_materials_consumption(client):
    """4. Анализ расхода материалов по выполнениям этапов"""
    print("\n" + "="*70)
    print("4. РАСХОД МАТЕРИАЛОВ НА ПРОИЗВОДСТВЕ")
    print("="*70)
    
    query = f"""
    SELECT 
        m.entity_id,
        m.assortment,
        m.quantity
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion_materials` m
    WHERE m.event_moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    LIMIT 20
    """
    
    try:
        results = list(client.query(query).result())
        print(f"Найдено {len(results)} записей о расходе материалов")
        
        for row in results[:5]:
            assort = row.assortment
            if assort:
                try:
                    data = json.loads(assort) if isinstance(assort, str) else assort
                    name = data.get('name', 'N/A') if isinstance(data, dict) else 'N/A'
                except:
                    name = str(assort)[:40]
            else:
                name = 'N/A'
            print(f"  {name}: {row.quantity}")
    except Exception as e:
        print(f"  Ошибка: {e}")


def analyze_losses(client):
    """5. Проверить документы списания (брак)"""
    print("\n" + "="*70)
    print("5. ДОКУМЕНТЫ СПИСАНИЯ (brv_loss) - БРАК")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_m
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_loss`
        GROUP BY id
    )
    SELECT 
        l.id,
        l.name,
        l.moment,
        l.sum,
        l.description
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_loss` l
    INNER JOIN latest lt ON l.id = lt.id AND l.event_moment = lt.max_m
    WHERE l.applicable = 'true'
      AND l.moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
    ORDER BY l.moment DESC
    LIMIT 10
    """
    
    try:
        results = list(client.query(query).result())
        print(f"Найдено {len(results)} документов списания за 30 дней")
        
        for row in results[:5]:
            moment_str = str(row.moment)[:10] if row.moment else 'N/A'
            desc = (row.description or '')[:30]
            print(f"  {moment_str} | {row.name[:40]} | Сумма: {row.sum} | {desc}")
    except Exception as e:
        print(f"  Таблица не найдена или ошибка: {e}")


def analyze_daily_stats(client):
    """6. Ежедневная статистика выполнений по станкам"""
    print("\n" + "="*70)
    print("6. ЕЖЕДНЕВНАЯ СТАТИСТИКА ВЫПОЛНЕНИЙ ПО СТАНКАМ (7 дней)")
    print("="*70)
    
    query = f"""
    WITH latest AS (
        SELECT id, MAX(event_moment) as max_m
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion`
        GROUP BY id
    )
    SELECT 
        DATE(c.moment) as day,
        REGEXP_EXTRACT(c.name, r'^(\\d{{4}})') as stage_code,
        COUNT(*) as completions,
        SUM(SAFE_CAST(c.sum AS FLOAT64)) as total_sum
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productionstagecompletion` c
    INNER JOIN latest l ON c.id = l.id AND c.event_moment = l.max_m
    WHERE c.applicable = 'true'
      AND c.moment >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    GROUP BY day, stage_code
    HAVING stage_code IS NOT NULL
    ORDER BY day DESC, completions DESC
    LIMIT 30
    """
    
    try:
        results = list(client.query(query).result())
        print(f"Статистика по {len(results)} комбинациям день/станок")
        
        current_day = None
        for row in results:
            day_str = str(row.day)
            if day_str != current_day:
                print(f"\n  📅 {day_str}")
                current_day = day_str
            print(f"     Станок {row.stage_code}: {row.completions} выполнений, сумма: {row.total_sum:.0f}")
    except Exception as e:
        print(f"  Ошибка: {e}")


def main():
    print("="*70)
    print("🔍 АНАЛИЗ ПРОИЗВОДСТВЕННЫХ ДАННЫХ МОДЕЛИ 103 ЭМАЛЬ")
    print(f"   Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*70)
    
    client = get_client()
    
    # Run analyses
    analyze_model_103(client)
    analyze_production_tasks(client)
    analyze_stage_completions(client)
    analyze_materials_consumption(client)
    analyze_losses(client)
    analyze_daily_stats(client)
    
    print("\n" + "="*70)
    print("✅ АНАЛИЗ ЗАВЕРШЁН")
    print("="*70)


if __name__ == "__main__":
    main()
