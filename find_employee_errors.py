"""
Поиск ошибок сотрудников в базе данных МойСклад
Период: сентябрь - ноябрь 2025
Project: moysklad-cloudreports
Dataset: MoiSklad
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic")

# Период анализа
START_DATE = "2025-09-01"
END_DATE = "2025-11-30"


def get_client():
    """Create authenticated BigQuery client"""
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery"]
    )
    return bigquery.Client(project=PROJECT_ID, credentials=credentials)


def check_losses(client):
    """Проверка списаний (loss) - потери товаров"""
    print("\n" + "="*60)
    print("1. СПИСАНИЯ (ПОТЕРИ ТОВАРОВ)")
    print("="*60)
    
    query = f"""
    SELECT
        l.name as doc_name,
        l.moment,
        l.sum,
        l.store,
        s.name as store_name,
        l.description,
        l.applicable,
        l.owner,
        e.name as employee_name
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_loss` l
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_store` s 
        ON REGEXP_EXTRACT(l.store, r'store/([^/]+)') = s.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(l.owner, r'employee/([^/]+)') = e.id
    WHERE l.moment >= '{START_DATE}'
        AND l.moment < '{END_DATE}'
    ORDER BY l.moment DESC
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено списаний: {len(rows)}")
        
        total_loss = 0
        for r in rows:
            loss_sum = float(r.sum or 0) / 100  # kopecks to rubles
            total_loss += loss_sum
            print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.doc_name} | {loss_sum:,.0f} руб | Склад: {r.store_name or 'N/A'} | Сотрудник: {r.employee_name or 'N/A'}")
            if r.description:
                print(f"    Причина: {r.description}")
        
        print(f"\nИТОГО списаний: {total_loss:,.0f} руб")
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_inventory_discrepancies(client):
    """Проверка расхождений при инвентаризации"""
    print("\n" + "="*60)
    print("2. РАСХОЖДЕНИЯ ПРИ ИНВЕНТАРИЗАЦИИ")
    print("="*60)
    
    query = f"""
    SELECT
        i.name as doc_name,
        i.moment,
        i.sum,
        s.name as store_name,
        i.state,
        e.name as employee_name
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_inventory` i
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_store` s 
        ON REGEXP_EXTRACT(i.store, r'store/([^/]+)') = s.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(i.owner, r'employee/([^/]+)') = e.id
    WHERE i.moment >= '{START_DATE}'
        AND i.moment < '{END_DATE}'
    ORDER BY i.moment DESC
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено инвентаризаций: {len(rows)}")
        
        for r in rows:
            inv_sum = float(r.sum or 0) / 100
            print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.doc_name} | Сумма: {inv_sum:,.0f} руб | Склад: {r.store_name or 'N/A'} | Сотрудник: {r.employee_name or 'N/A'}")
        
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_inventory_positions(client):
    """Детали позиций инвентаризации с отклонениями"""
    print("\n" + "="*60)
    print("3. ПОЗИЦИИ ИНВЕНТАРИЗАЦИИ С РАСХОЖДЕНИЯМИ")
    print("="*60)
    
    query = f"""
    SELECT
        i.name as inventory_name,
        i.moment,
        ip.correctionAmount,
        ip.correctionSum,
        ip.calculatedQuantity,
        ip.quantity as actual_quantity,
        p.name as product_name,
        s.name as store_name
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_inventory_positions` ip
    JOIN `{PROJECT_ID}.{DATASET_ID}.brv_inventory` i ON ip.entity_id = i.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_product` p 
        ON REGEXP_EXTRACT(ip.assortment, r'product/([^/]+)') = p.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_store` s 
        ON REGEXP_EXTRACT(i.store, r'store/([^/]+)') = s.id
    WHERE i.moment >= '{START_DATE}'
        AND i.moment < '{END_DATE}'
        AND SAFE_CAST(ip.correctionAmount AS FLOAT64) != 0
    ORDER BY ABS(SAFE_CAST(ip.correctionSum AS FLOAT64)) DESC
    LIMIT 100
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено позиций с расхождениями: {len(rows)}")
        
        total_correction = 0
        for r in rows:
            correction_sum = float(r.correctionSum or 0) / 100
            correction_amt = float(r.correctionAmount or 0)
            total_correction += abs(correction_sum)
            if abs(correction_sum) > 100:  # Показываем только значимые расхождения
                print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.product_name or 'N/A'}")
                print(f"    Расчёт: {float(r.calculatedQuantity or 0):.0f} | Факт: {float(r.actual_quantity or 0):.0f} | Разница: {correction_amt:.0f} шт | Сумма: {correction_sum:,.0f} руб")
        
        print(f"\nИТОГО расхождений по сумме: {total_correction:,.0f} руб")
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_cancelled_documents(client):
    """Проверка отменённых документов (applicable = 'false')"""
    print("\n" + "="*60)
    print("4. ОТМЕНЁННЫЕ/НЕПРОВЕДЁННЫЕ ДОКУМЕНТЫ")
    print("="*60)
    
    # Проверяем разные типы документов
    doc_types = [
        ("brv_demand", "Отгрузки"),
        ("brv_customerorder", "Заказы покупателей"),
        ("brv_supply", "Приёмки"),
        ("brv_move", "Перемещения"),
        ("brv_processing", "Производство"),
    ]
    
    for table, doc_type_name in doc_types:
        query = f"""
        SELECT
            d.name as doc_name,
            d.moment,
            d.sum,
            e.name as employee_name,
            d.applicable
        FROM `{PROJECT_ID}.{DATASET_ID}.{table}` d
        LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
            ON REGEXP_EXTRACT(d.owner, r'employee/([^/]+)') = e.id
        WHERE d.moment >= '{START_DATE}'
            AND d.moment < '{END_DATE}'
            AND d.applicable = 'false'
        ORDER BY d.moment DESC
        LIMIT 50
        """
        
        try:
            rows = list(client.query(query).result())
            if rows:
                print(f"\n{doc_type_name} (непроведённых): {len(rows)}")
                total = 0
                for r in rows:
                    doc_sum = float(r.sum or 0) / 100
                    total += doc_sum
                    print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.doc_name} | {doc_sum:,.0f} руб | Сотрудник: {r.employee_name or 'N/A'}")
                print(f"  Итого: {total:,.0f} руб")
        except Exception as e:
            print(f"Ошибка {table}: {e}")


def check_counterparty_adjustments(client):
    """Проверка корректировок взаиморасчётов с контрагентами"""
    print("\n" + "="*60)
    print("5. КОРРЕКТИРОВКИ ВЗАИМОРАСЧЁТОВ")
    print("="*60)
    
    query = f"""
    SELECT
        ca.name as doc_name,
        ca.moment,
        ca.sum,
        c.name as counterparty_name,
        e.name as employee_name
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_counterpartyadjustment` ca
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_counterparty` c 
        ON REGEXP_EXTRACT(ca.agent, r'counterparty/([^/]+)') = c.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(ca.owner, r'employee/([^/]+)') = e.id
    WHERE ca.moment >= '{START_DATE}'
        AND ca.moment < '{END_DATE}'
    ORDER BY ABS(SAFE_CAST(ca.sum AS FLOAT64)) DESC
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено корректировок: {len(rows)}")
        
        total_adjustment = 0
        for r in rows:
            adj_sum = float(r.sum or 0) / 100
            total_adjustment += adj_sum
            print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.doc_name} | {adj_sum:,.0f} руб | Контрагент: {r.counterparty_name or 'N/A'} | Сотрудник: {r.employee_name or 'N/A'}")
        
        print(f"\nИТОГО корректировок: {total_adjustment:,.0f} руб")
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_returns(client):
    """Проверка возвратов от покупателей"""
    print("\n" + "="*60)
    print("6. ВОЗВРАТЫ ОТ ПОКУПАТЕЛЕЙ")
    print("="*60)
    
    query = f"""
    SELECT
        sr.name as doc_name,
        sr.moment,
        sr.sum,
        c.name as customer_name,
        s.name as store_name,
        e.name as employee_name,
        sr.description
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_salesreturn` sr
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_counterparty` c 
        ON REGEXP_EXTRACT(sr.agent, r'counterparty/([^/]+)') = c.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_store` s 
        ON REGEXP_EXTRACT(sr.store, r'store/([^/]+)') = s.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(sr.owner, r'employee/([^/]+)') = e.id
    WHERE sr.moment >= '{START_DATE}'
        AND sr.moment < '{END_DATE}'
        AND sr.applicable = 'true'
    ORDER BY SAFE_CAST(sr.sum AS FLOAT64) DESC
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено возвратов: {len(rows)}")
        
        total_returns = 0
        for r in rows:
            ret_sum = float(r.sum or 0) / 100
            total_returns += ret_sum
            print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.doc_name} | {ret_sum:,.0f} руб | Клиент: {r.customer_name or 'N/A'} | Сотрудник: {r.employee_name or 'N/A'}")
            if r.description:
                print(f"    Причина: {r.description}")
        
        print(f"\nИТОГО возвратов: {total_returns:,.0f} руб")
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_employee_activity_summary(client):
    """Сводка по сотрудникам - кто сколько ошибок/проблем создал"""
    print("\n" + "="*60)
    print("7. СВОДКА ПО СОТРУДНИКАМ (проблемные документы)")
    print("="*60)
    
    query = f"""
    WITH employee_issues AS (
        -- Списания
        SELECT owner, 'Списание' as issue_type, sum FROM `{PROJECT_ID}.{DATASET_ID}.brv_loss`
        WHERE moment >= '{START_DATE}' AND moment < '{END_DATE}'
        
        UNION ALL
        
        -- Отменённые отгрузки
        SELECT owner, 'Отменённая отгрузка' as issue_type, sum FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand`
        WHERE moment >= '{START_DATE}' AND moment < '{END_DATE}' AND applicable = 'false'
        
        UNION ALL
        
        -- Корректировки
        SELECT owner, 'Корректировка' as issue_type, sum FROM `{PROJECT_ID}.{DATASET_ID}.brv_counterpartyadjustment`
        WHERE moment >= '{START_DATE}' AND moment < '{END_DATE}'
    )
    SELECT
        e.name as employee_name,
        ei.issue_type,
        COUNT(*) as issue_count,
        SUM(SAFE_CAST(ei.sum AS FLOAT64)) / 100 as total_sum
    FROM employee_issues ei
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(ei.owner, r'employee/([^/]+)') = e.id
    GROUP BY e.name, ei.issue_type
    ORDER BY total_sum DESC
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Найдено записей: {len(rows)}")
        
        for r in rows:
            print(f"  {r.employee_name or 'N/A'} | {r.issue_type} | Кол-во: {r.issue_count} | Сумма: {r.total_sum:,.0f} руб")
        
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def check_production_issues(client):
    """Проверка проблем с производством"""
    print("\n" + "="*60)
    print("8. ПРОБЛЕМЫ С ПРОИЗВОДСТВОМ")
    print("="*60)
    
    # Незакрытые производственные задачи
    query = f"""
    SELECT
        pt.name as task_name,
        pt.moment,
        pt.state,
        st.name as state_name,
        e.name as employee_name,
        pt.deliveryPlannedMoment as planned_date
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productiontask` pt
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_state` st 
        ON REGEXP_EXTRACT(pt.state, r'state/([^/]+)') = st.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_employee` e 
        ON REGEXP_EXTRACT(pt.owner, r'employee/([^/]+)') = e.id
    WHERE pt.moment >= '{START_DATE}'
        AND pt.moment < '{END_DATE}'
        AND pt.applicable = 'true'
    ORDER BY pt.moment DESC
    LIMIT 50
    """
    
    try:
        rows = list(client.query(query).result())
        print(f"Производственных задач за период: {len(rows)}")
        
        for r in rows:
            print(f"  {r.moment[:10] if r.moment else 'N/A'} | {r.task_name} | Статус: {r.state_name or 'N/A'} | Сотрудник: {r.employee_name or 'N/A'}")
            if r.planned_date:
                print(f"    План: {r.planned_date[:10]}")
        
        return rows
    except Exception as e:
        print(f"Ошибка: {e}")
        return []


def main():
    print("="*60)
    print("АНАЛИЗ ОШИБОК СОТРУДНИКОВ В БАЗЕ ДАННЫХ")
    print(f"Период: {START_DATE} - {END_DATE}")
    print(f"Project: {PROJECT_ID}")
    print(f"Dataset: {DATASET_ID}")
    print("="*60)
    
    client = get_client()
    
    # Проверяем разные типы ошибок
    check_losses(client)
    check_inventory_discrepancies(client)
    check_inventory_positions(client)
    check_cancelled_documents(client)
    check_counterparty_adjustments(client)
    check_returns(client)
    check_employee_activity_summary(client)
    check_production_issues(client)
    
    print("\n" + "="*60)
    print("АНАЛИЗ ЗАВЕРШЁН")
    print("="*60)


if __name__ == "__main__":
    main()
