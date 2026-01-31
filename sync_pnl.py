"""
Синхронизация данных прибыльности из МойСклад API
Получает себестоимость проданных товаров и операционные расходы
"""
import requests
import getpass
from google.cloud import bigquery
from google.oauth2 import service_account
from datetime import datetime, timedelta
import json
import time

# Get token
token = getpass.getpass("MoySklad API Token: ")

headers = {
    "Authorization": f"Bearer {token}",
    "Accept-Encoding": "gzip"
}

creds = service_account.Credentials.from_service_account_file(
    'e:/AG/Big Query Da analytic/moysklad-sync-key.json'
)
bq_client = bigquery.Client(project='moysklad-cloudreports', credentials=creds)

def get_profit_report(moment_from, moment_to, retries=3):
    """Получить отчёт прибыльности за период"""
    url = "https://api.moysklad.ru/api/remap/1.2/report/profit/byproduct"
    params = {
        "momentFrom": moment_from,
        "momentTo": moment_to
    }
    
    all_rows = []
    offset = 0
    limit = 1000
    
    while True:
        params["offset"] = offset
        params["limit"] = limit
        
        for attempt in range(retries):
            try:
                response = requests.get(url, headers=headers, params=params, timeout=60)
                break
            except requests.exceptions.Timeout:
                if attempt < retries - 1:
                    print(f"таймаут, попытка {attempt+2}...", end=" ")
                    time.sleep(3)
                else:
                    print("ОШИБКА ТАЙМАУТА")
                    return None
            except (requests.exceptions.ConnectionError, ConnectionResetError) as e:
                if attempt < retries - 1:
                    print(f"соединение разорвано, попытка {attempt+2}...", end=" ")
                    time.sleep(5)  # Larger pause for connection reset
                else:
                    print(f"ОШИБКА СОЕДИНЕНИЯ: {e}")
                    return None
            except Exception as e:
                print(f"ОШИБКА: {e}")
                return None
        
        if response.status_code != 200:
            print(f"Ошибка API: {response.status_code} - {response.text[:200]}")
            return None
            
        data = response.json()
        rows = data.get("rows", [])
        
        if not rows:
            break
            
        all_rows.extend(rows)
        
        if len(rows) < limit:
            break
            
        offset += limit
        time.sleep(0.1)
    
    return all_rows

def aggregate_by_month(rows, month_str):
    """Агрегировать данные отчёта по организации"""
    result = {}
    
    for row in rows:
        # Себестоимость проданного
        cost = row.get("sellCostSum", 0)  # Общая себестоимость, уже в копейках
        # Отдельно прибыль/выручка если нужно
        sell_sum = row.get("sellSum", 0) / 100
        profit = row.get("profit", 0) / 100
        
        org_name = "Все"  # Отчёт не разбивается по организациям в этом формате
        
        if org_name not in result:
            result[org_name] = {"cost": 0, "revenue": 0, "profit": 0}
        
        result[org_name]["cost"] += cost
        result[org_name]["revenue"] += sell_sum
        result[org_name]["profit"] += profit
    
    return result

# Генерация периодов по месяцам
print("Загрузка отчётов прибыльности по месяцам...")
print("="*60)

monthly_data = []
current = datetime(2024, 1, 1)
end = datetime.now()

while current <= end:
    month_str = current.strftime('%Y-%m')
    moment_from = current.strftime('%Y-%m-%d 00:00:00')
    
    # Последний день месяца
    if current.month == 12:
        next_month = datetime(current.year + 1, 1, 1)
    else:
        next_month = datetime(current.year, current.month + 1, 1)
    last_day = next_month - timedelta(days=1)
    moment_to = last_day.strftime('%Y-%m-%d 23:59:59')
    
    print(f"  {month_str}...", end=" ")
    
    rows = get_profit_report(moment_from, moment_to)
    if rows:
        # sellCostSum = себестоимость проданного
        # returnCostSum = себестоимость возвратов (вычитаем)
        sell_cost = sum(r.get("sellCostSum", 0) for r in rows) / 100
        return_cost = sum(r.get("returnCostSum", 0) for r in rows) / 100
        total_cost = sell_cost - return_cost  # Чистая себестоимость
        
        sell_sum = sum(r.get("sellSum", 0) for r in rows) / 100
        return_sum = sum(r.get("returnSum", 0) for r in rows) / 100
        total_revenue = sell_sum - return_sum  # Чистая выручка
        
        total_profit = sum(r.get("profit", 0) for r in rows) / 100
        print(f"Себестоимость: {total_cost:,.0f} (возвраты: -{return_cost:,.0f})")
        
        monthly_data.append({
            "month": month_str,
            "cost_of_goods_sold": total_cost,
            "revenue_from_report": total_revenue,
            "profit": total_profit,
            "sync_time": datetime.now().isoformat()
        })
    else:
        print("нет данных")
    
    current = next_month
    time.sleep(0.2)

# Сохраняем в BigQuery
if monthly_data:
    table_id = "moysklad-cloudreports.MoiSklad_Sync.brv_monthly_pnl"
    
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE",
        autodetect=True
    )
    
    job = bq_client.load_table_from_json(monthly_data, table_id, job_config=job_config)
    job.result()
    
    print(f"\n✅ Сохранено {len(monthly_data)} месяцев в brv_monthly_pnl")

print("\n✅ ГОТОВО!")
