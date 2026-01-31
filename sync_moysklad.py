"""
MoySklad → BigQuery Sync Script
================================
Синхронизирует данные из МойСклад API напрямую в BigQuery.
Использует ТОЛЬКО GET запросы (read-only, без риска изменений).

Запуск: python sync_moysklad.py
Токен вводится в консоли при запуске.
"""

import requests
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
SYNC_STATE_FILE = Path("e:/AG/Big Query Da analytic/sync_state.json")

# МойСклад API base URL
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

# Rate limiting: max 100 requests per 5 seconds
REQUEST_DELAY = 0.1  # 100ms between requests

# Russian names for entities
ENTITY_NAMES = {
    "product": "Товары",
    "variant": "Модификации",
    "productfolder": "Группы товаров",
    "counterparty": "Контрагенты (Клиенты/Поставщики)",
    "organization": "Мои юр. лица",
    "store": "Склады",
    "customerorder": "Заказы покупателей",
    "demand": "Отгрузки (Реализации)",
    "supply": "Приемки (Поступления)",
    "paymentin": "Входящие платежи",
    "paymentout": "Исходящие платежи",
    "cashout": "Расходные ордера",
    "cashin": "Приходные ордера",
    "move": "Перемещения",
    "enter": "Оприходования",
    "loss": "Списания",
    "processingorder": "Заказы на производство",
    "processing": "Техоперации (Производство)",
    "productiontask": "Производственные задания",
    "employee": "Сотрудники",
    "salesreturn": "Возвраты покупателей",
    "expenseitem": "Статьи расходов",
    "purchaseorder": "Заказы поставщикам",
    "purchasereturn": "Возвраты поставщикам",
    "invoicein": "Счета поставщиков",
    "invoiceout": "Счета покупателям",
    "contract": "Договоры",
    "project": "Проекты",
    "retaildemand": "Розничные продажи (Чеки)",
    "retailsalesreturn": "Розничные возвраты",
    "internalorder": "Внутренние заказы",
    "inventory": "Инвентаризации",
    "bonustransaction": "Бонусные операции",
    "prepayment": "Предоплаты",
    "prepaymentreturn": "Возвраты предоплат",
    "commissionreportin": "Отчеты комиссионера",
    "commissionreportout": "Отчеты комитента",
    "pricelist": "Прайс-листы",
    "bundle": "Комплекты",
    "service": "Услуги",
    "currency": "Валюты",
    "country": "Страны",
    "region": "Регионы",
    "facturein": "Счета-фактуры полученные",
    "factureout": "Счета-фактуры выданные",
    "retailshift": "Розничные смены",
    "retaildrawercashin": "Внесение денег",
    "retaildrawercashout": "Выплата денег",
    "processingplan": "Техкарты",
    "processingplanfolder": "Папки техкарт",
    "productionstageschema": "Схемы этапов",
    "productionstage": "Этапы производства",
    "productionstagecompletion": "Выполнение этапов",
    "assortment": "Остатки (Снимок)",
}

# Entities to sync with their API endpoints and BQ table names
ENTITIES = {
    "product": {
        "endpoint": "/entity/product",
        "table": "brv_product",
        "has_positions": False
    },
    "variant": {
        "endpoint": "/entity/variant",
        "table": "brv_variant",
        "has_positions": False
    },
    "productfolder": {
        "endpoint": "/entity/productfolder",
        "table": "brv_productfolder",
        "has_positions": False
    },
    "counterparty": {
        "endpoint": "/entity/counterparty",
        "table": "brv_counterparty",
        "has_positions": False
    },
    "organization": {
        "endpoint": "/entity/organization",
        "table": "brv_organization",
        "has_positions": False
    },
    "store": {
        "endpoint": "/entity/store",
        "table": "brv_store",
        "has_positions": False
    },
    "customerorder": {
        "endpoint": "/entity/customerorder",
        "table": "brv_customerorder",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_customerorder_positions",
        "expand": "positions"
    },
    "demand": {
        "endpoint": "/entity/demand",
        "table": "brv_demand",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_demand_positions",
        "expand": "positions"
    },
    "supply": {
        "endpoint": "/entity/supply",
        "table": "brv_supply",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_supply_positions",
        "expand": "positions"
    },
    "paymentin": {
        "endpoint": "/entity/paymentin",
        "table": "brv_paymentin",
        "has_positions": False
    },
    "paymentout": {
        "endpoint": "/entity/paymentout",
        "table": "brv_paymentout",
        "has_positions": False
    },
    "cashout": {
        "endpoint": "/entity/cashout",
        "table": "brv_cashout",
        "has_positions": False
    },
    "cashin": {
        "endpoint": "/entity/cashin",
        "table": "brv_cashin",
        "has_positions": False
    },
    "move": {
        "endpoint": "/entity/move",
        "table": "brv_move",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_move_positions",
        "expand": "positions"
    },
    "enter": {
        "endpoint": "/entity/enter",
        "table": "brv_enter",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_enter_positions",
        "expand": "positions"
    },
    "loss": {
        "endpoint": "/entity/loss",
        "table": "brv_loss",
        "has_positions": True,
        "positions_table": "brv_loss_positions",
        "expand": "positions"
    },
    "processingorder": {
        "endpoint": "/entity/processingorder",
        "table": "brv_processingorder",
        "has_positions": True,
        "positions_table": "brv_processingorder_positions"
    },
    "processing": {
        "endpoint": "/entity/processing",
        "table": "brv_processing",
        "has_positions": False,
        "expand": "materials,products",
        "sub_tables": [
            {"endpoint": "materials", "table": "brv_processing_materials"},
            {"endpoint": "products", "table": "brv_processing_products"}
        ]
    },
    "productiontask": {
        "endpoint": "/entity/productiontask",
        "table": "brv_productiontask",
        "has_positions": False
    },
    "employee": {
        "endpoint": "/entity/employee",
        "table": "brv_employee",
        "has_positions": False
    },
    "salesreturn": {
        "endpoint": "/entity/salesreturn",
        "table": "brv_salesreturn",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_salesreturn_positions",
        "expand": "positions"
    },
    "expenseitem": {
        "endpoint": "/entity/expenseitem",
        "table": "brv_expenseitem",
        "has_positions": False
    },
    # ==================== ДОПОЛНИТЕЛЬНЫЕ СУЩНОСТИ ====================
    "purchaseorder": {
        "endpoint": "/entity/purchaseorder",
        "table": "brv_purchaseorder",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_purchaseorder_positions",
        "expand": "positions"
    },
    "purchasereturn": {
        "endpoint": "/entity/purchasereturn",
        "table": "brv_purchasereturn",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_purchasereturn_positions",
        "expand": "positions"
    },
    "invoicein": {
        "endpoint": "/entity/invoicein",
        "table": "brv_invoicein",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_invoicein_positions",
        "expand": "positions"
    },
    "invoiceout": {
        "endpoint": "/entity/invoiceout",
        "table": "brv_invoiceout",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_invoiceout_positions",
        "expand": "positions"
    },
    "contract": {
        "endpoint": "/entity/contract",
        "table": "brv_contract",
        "has_positions": False
    },
    "project": {
        "endpoint": "/entity/project",
        "table": "brv_project",
        "has_positions": False
    },
    "retaildemand": {
        "endpoint": "/entity/retaildemand",
        "table": "brv_retaildemand",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_retaildemand_positions",
        "expand": "positions"
    },
    "retailsalesreturn": {
        "endpoint": "/entity/retailsalesreturn",
        "table": "brv_retailsalesreturn",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_retailsalesreturn_positions",
        "expand": "positions"
    },
    "internalorder": {
        "endpoint": "/entity/internalorder",
        "table": "brv_internalorder",
        "has_positions": True,
        "positions_table": "brv_internalorder_positions"
    },
    "inventory": {
        "endpoint": "/entity/inventory",
        "table": "brv_inventory",
        "has_positions": True,
        "positions_table": "brv_inventory_positions"
    },
    "bonustransaction": {
        "endpoint": "/entity/bonustransaction",
        "table": "brv_bonustransaction",
        "has_positions": False
    },
    "prepayment": {
        "endpoint": "/entity/prepayment",
        "table": "brv_prepayment",
        "has_positions": True,
        "positions_table": "brv_prepayment_positions"
    },
    "prepaymentreturn": {
        "endpoint": "/entity/prepaymentreturn",
        "table": "brv_prepaymentreturn",
        "has_positions": True,
        "positions_table": "brv_prepaymentreturn_positions"
    },
    "commissionreportin": {
        "endpoint": "/entity/commissionreportin",
        "table": "brv_commissionreportin",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_commissionreportin_positions",
        "expand": "positions"
    },
    "commissionreportout": {
        "endpoint": "/entity/commissionreportout",
        "table": "brv_commissionreportout",
        "has_positions": True,
        "has_positions": True,
        "positions_table": "brv_commissionreportout_positions",
        "expand": "positions"
    },
    "pricelist": {
        "endpoint": "/entity/pricelist",
        "table": "brv_pricelist",
        "has_positions": True,
        "positions_table": "brv_pricelist_positions"
    },
    "bundle": {
        "endpoint": "/entity/bundle",
        "table": "brv_bundle",
        "has_positions": False
    },
    "service": {
        "endpoint": "/entity/service",
        "table": "brv_service",
        "has_positions": False
    },
    "currency": {
        "endpoint": "/entity/currency",
        "table": "brv_currency",
        "has_positions": False,
        "no_filter": True  # Не поддерживает filter и order
    },
    "country": {
        "endpoint": "/entity/country",
        "table": "brv_country",
        "has_positions": False
    },
    "region": {
        "endpoint": "/entity/region",
        "table": "brv_region",
        "has_positions": False
    },
    "facturein": {
        "endpoint": "/entity/facturein",
        "table": "brv_facturein",
        "has_positions": False
    },
    "factureout": {
        "endpoint": "/entity/factureout",
        "table": "brv_factureout",
        "has_positions": False
    },
    "retailshift": {
        "endpoint": "/entity/retailshift",
        "table": "brv_retailshift",
        "has_positions": False
    },
    "retaildrawercashin": {
        "endpoint": "/entity/retaildrawercashin",
        "table": "brv_retaildrawercashin",
        "has_positions": False
    },
    "retaildrawercashout": {
        "endpoint": "/entity/retaildrawercashout",
        "table": "brv_retaildrawercashout",
        "has_positions": False
    },
    "processingplan": {
        "endpoint": "/entity/processingplan",
        "table": "brv_processingplan",
        "has_positions": False
    },
    # Следующие сущности не поддерживают filter=updated - загружаются полностью каждый раз
    "processingplanfolder": {
        "endpoint": "/entity/processingplanfolder",
        "table": "brv_processingplanfolder",
        "has_positions": False,
        "no_filter": True  # Полная загрузка каждый раз
    },
    # productionstageschema и productionstage отключены из-за ошибки 412
    "productionstagecompletion": {
        "endpoint": "/entity/productionstagecompletion",
        "table": "brv_productionstagecompletion",
        "has_positions": False,
        "filter_field": "moment", # Используем дату документа вместо системной
        "expand": "materials,products",
        "sub_tables": [
            {"endpoint": "materials", "table": "brv_productionstagecompletion_materials"},
            {"endpoint": "products", "table": "brv_productionstagecompletion_products"}
        ]
    },
    "assortment": {
        "endpoint": "/entity/assortment",
        "table": "brv_assortment",
        "has_positions": False,
        "no_filter": True  # Assortment is a snapshot, always full sync
    },
}


class MoySkladSync:
    """Синхронизатор данных МойСклад → BigQuery"""
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json",
            "Connection": "keep-alive" 
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        self.bq_client = self._init_bigquery()
        self.sync_state = self._load_sync_state()
        self.stats = {"fetched": 0, "errors": 0}
    
    def _init_bigquery(self):
        """Инициализация BigQuery клиента"""
        creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    
    def _load_sync_state(self) -> dict:
        """Загрузка состояния последней синхронизации"""
        if SYNC_STATE_FILE.exists():
            with open(SYNC_STATE_FILE) as f:
                return json.load(f)
        return {}
    
    def _save_sync_state(self):
        """Сохранение состояния синхронизации"""
        with open(SYNC_STATE_FILE, "w") as f:
            json.dump(self.sync_state, f, indent=2, default=str)
    
    def _get_last_sync(self, entity_name: str) -> str:
        """Получить timestamp последней синхронизации для сущности"""
        return self.sync_state.get(entity_name, "2020-01-01 00:00:00")
    
    def _set_last_sync(self, entity_name: str, timestamp: str):
        """Установить timestamp последней синхронизации"""
        self.sync_state[entity_name] = timestamp
        self._save_sync_state()
    
    def _api_get(self, endpoint: str, params: dict = None, retry_count: int = 0) -> dict:
        """
        GET запрос к API МойСклад
        ЭТО ЕДИНСТВЕННЫЙ ТИП ЗАПРОСА - ТОЛЬКО ЧТЕНИЕ!
        """
        url = f"{API_BASE}{endpoint}"
        max_retries = 3
        
        try:
            # time.sleep(REQUEST_DELAY)  # Rate limiting handled by logic usually, but keep simple
            response = self.session.get(url, params=params, timeout=120)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            if retry_count < max_retries:
                wait_time = 5 * (retry_count + 1)
                print(f"  ⏳ Таймаут, ожидание {wait_time}с, попытка {retry_count + 2}/{max_retries + 1}...")
                time.sleep(wait_time)
                return self._api_get(endpoint, params, retry_count + 1)
            raise
        except (requests.exceptions.ConnectionError, ConnectionResetError) as e:
            if retry_count < max_retries:
                wait_time = 5 * (retry_count + 1)
                print(f"  🔄 Соединение разорвано, ожидание {wait_time}с, попытка {retry_count + 2}/{max_retries + 1}...")
                time.sleep(wait_time)
                return self._api_get(endpoint, params, retry_count + 1)
            raise
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                # Rate limit exceeded, wait and retry
                retry_after = int(response.headers.get("X-Lognex-Retry-After", 5000)) / 1000
                print(f"  ⏳ Rate limit, ожидание {retry_after:.1f}с...")
                time.sleep(retry_after)
                return self._api_get(endpoint, params, retry_count)
            raise e
    
    def fetch_entity(self, entity_name: str, config: dict, full_sync: bool = False) -> list:
        """
        Получить все записи сущности (с инкрементальной фильтрацией)
        """
        endpoint = config["endpoint"]
        no_filter = config.get("no_filter", False)
        
        # Определяем фильтр по updated
        if full_sync or no_filter:
            filter_param = None
            if no_filter:
                print(f"  📥 Полная загрузка (сущность не поддерживает фильтр)...")
            else:
                print(f"  📥 Полная синхронизация...")
        else:
            last_sync = self._get_last_sync(entity_name)
            filter_param = f"updated>={last_sync}"
            print(f"  📥 Инкрементально с {last_sync}...")
        
        all_rows = []
        offset = 0
        
        # Если используется expand, уменьшаем лимит, чтобы не перегружать API
        if config.get("expand"):
            limit = 50
        else:
            limit = 1000
        
        # Адаптивный лимит: начинаем с максимума, снижаем при ошибках
        if config.get("expand"):
            limit = 100  # Для expand 1000 - это слишком тяжело, начинаем с 100
        else:
            limit = 1000
            
        while True:
            params = {
                "limit": limit,
                "offset": offset
            }
            # Для no_filter сущностей не используем order (многие не поддерживают)
            if not no_filter:
                params["order"] = "updated,asc"
            if filter_param:
                params["filter"] = filter_param
            
            # Добавляем expand если есть в конфиге
            if "expand" in config:
                params["expand"] = config["expand"]
            
            try:
                data = self._api_get(endpoint, params)
                rows = data.get("rows", [])
                
                if not rows:
                    break
                
                all_rows.extend(rows)
                self.stats["fetched"] += len(rows)
                
                print(f"    Получено {len(all_rows)} записей (пакет {len(rows)})...")
                
                if len(rows) < limit:
                    break
                
                offset += limit
                
            except Exception as e:
                # АДАПТИВНОЕ СНИЖЕНИЕ НАГРУЗКИ
                if limit > 10:
                    new_limit = int(limit / 2)
                    print(f"  ⚠️ Ошибка загрузки пакета ({limit}): {e}")
                    print(f"  📉 Снижаем размер пакета: {limit} -> {new_limit} и пробуем снова...")
                    limit = new_limit
                    time.sleep(2) # Даем серверу передышку
                    continue # Повторяем тот же offset с новым лимитом
                else:
                    print(f"  ❌ Не удалось загрузить даже с минимальным пакетом ({limit}).")
                    raise e
        
        return all_rows
    
    def fetch_positions(self, parent_id: str, entity_endpoint: str, suffix: str = "/positions") -> list:
        """Получить позиции или под-списки документа"""
        endpoint = f"{entity_endpoint}/{parent_id}{suffix}"
        
        all_positions = []
        offset = 0
        limit = 1000
        
        while True:
            params = {"limit": limit, "offset": offset}
            data = self._api_get(endpoint, params)
            rows = data.get("rows", [])
            
            if not rows:
                break
            
            # Добавляем entity_id (parent) к каждой позиции
            for row in rows:
                row["entity_id"] = parent_id
            
            all_positions.extend(rows)
            
            if len(rows) < limit:
                break
            
            offset += limit
        
        return all_positions
    
    # Поля которые вызывают проблемы со схемой в BigQuery
    SKIP_FIELDS = {
        'moves', 'shipmentAddress', 'shipmentAddressFull', 'purchaseOrders', 
        'salesReturns', 'payments', 'demands', 'supplies', 'supply',
        'invoicesOut', 'invoicesIn', 'factureOut', 'factureIn',
        'operations', 'accounts', 'overhead',
        'positions', 'customerOrders', 'returns'
    }
    
    def transform_for_bigquery(self, row: dict) -> dict:
        """
        Трансформация записи для BigQuery
        - Все значения приводятся к STRING (как в CloudReports схеме)
        - Добавляется event_moment
        - Пропускаются проблемные поля
        """
        result = {
            "entity_id": row.get("id", ""),
            "event_moment": datetime.utcnow().isoformat()
        }
        
        for key, value in row.items():
            # Пропускаем проблемные поля
            if key in self.SKIP_FIELDS:
                continue
                
            if key == "id":
                result["id"] = str(value) if value else ""
            elif isinstance(value, bool):
                # ВАЖНО: проверка bool ПЕРЕД int, т.к. bool это подкласс int
                result[key] = str(value).lower()
            elif isinstance(value, dict):
                # Вложенный объект - извлекаем href, КРОМЕ state (его сохраняем как json полностью)
                if key == "state":
                     result[key] = json.dumps(value, ensure_ascii=False)
                elif key in ("pack", "effectiveVat"):
                     # Эти поля BigQuery не может автоматически определить (то объект, то null), сохраняем как JSON
                     result[key] = json.dumps(value, ensure_ascii=False)
                elif "meta" in value and "href" in value["meta"]:
                    result[key] = value["meta"]["href"]
                else:
                    result[key] = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, list):
                result[key] = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, (int, float)):
                result[key] = str(value)
            elif value is None:
                result[key] = ""
            else:
                result[key] = str(value)
        
        return result
    
    def upsert_to_bigquery(self, table_name: str, rows: list, full_sync: bool = False):
        """
        Загрузка данных в BigQuery
        - full_sync=True: полная замена таблицы
        - full_sync=False: MERGE (обновление/добавление по id)
        """
        if not rows:
            print(f"    Нет данных для загрузки в {table_name}")
            return
        
        full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
        
        # Трансформируем данные
        transformed = [self.transform_for_bigquery(row) for row in rows]
        
        print(f"    Загрузка {len(transformed)} записей в {table_name}...")
        
        try:
            if full_sync:
                # Полная замена - удаляем и загружаем заново
                self.bq_client.delete_table(full_table, not_found_ok=True)
                
                job_config = bigquery.LoadJobConfig(
                    write_disposition="WRITE_TRUNCATE",
                    autodetect=True
                )
                
                job = self.bq_client.load_table_from_json(
                    transformed,
                    full_table,
                    job_config=job_config
                )
                job.result()
            else:
                # Инкрементальная: загружаем во временную таблицу, потом DELETE/INSERT по id
                temp_table = f"{full_table}_temp_{int(datetime.utcnow().timestamp())}"
                
                # Загружаем во временную таблицу
                job_config = bigquery.LoadJobConfig(
                    write_disposition="WRITE_TRUNCATE",
                    autodetect=True
                )
                
                job = self.bq_client.load_table_from_json(
                    transformed,
                    temp_table,
                    job_config=job_config
                )
                job.result()
                
                try:
                    # Проверяем существует ли основная таблица
                    main_table_ref = self.bq_client.get_table(full_table)
                    temp_table_ref = self.bq_client.get_table(temp_table)
                    
                    # Получаем пересечение колонок
                    main_cols = {f.name: f.field_type for f in main_table_ref.schema}
                    temp_cols = {f.name for f in temp_table_ref.schema}
                    common_cols = main_cols.keys() & temp_cols
                    
                    if not common_cols:
                        raise Exception("Нет общих колонок между таблицами")
                    
                    # Маппинг типов схемы BigQuery → SQL типы
                    type_map = {
                        "FLOAT": "FLOAT64",
                        "INTEGER": "INT64",
                        "BOOLEAN": "BOOL"
                    }
                    
                    # Экранируем имена колонок backticks для reserved keywords
                    cols_escaped = [f"`{c}`" for c in sorted(common_cols)]
                    cols_str = ", ".join(cols_escaped)
                    
                    # Для SELECT добавляем SAFE_CAST к типу основной таблицы (SAFE_CAST возвращает NULL при ошибке)
                    def get_sql_type(schema_type):
                        return type_map.get(schema_type, schema_type)
                    
                    select_cols = [f"SAFE_CAST(`{c}` AS {get_sql_type(main_cols[c])}) AS `{c}`" for c in sorted(common_cols)]
                    select_str = ", ".join(select_cols)
                    
                    # Удаляем записи с теми же id
                    if 'id' in common_cols:
                        delete_query = f"""
                        DELETE FROM `{full_table}` 
                        WHERE id IN (SELECT id FROM `{temp_table}`)
                        """
                        self.bq_client.query(delete_query).result()
                    
                    # Вставляем с указанием колонок и приведением типов
                    insert_query = f"""
                    INSERT INTO `{full_table}` ({cols_str})
                    SELECT {select_str} FROM `{temp_table}`
                    """
                    self.bq_client.query(insert_query).result()
                    
                except Exception as table_err:
                    # Если таблица не существует, создаём из временной
                    if "Not found" in str(table_err):
                        copy_query = f"CREATE TABLE `{full_table}` AS SELECT * FROM `{temp_table}`"
                        self.bq_client.query(copy_query).result()
                    else:
                        raise table_err
                
                # Удаляем временную таблицу
                self.bq_client.delete_table(temp_table, not_found_ok=True)
            
            print(f"    ✅ Загружено {len(transformed)} записей в {table_name}")
            
        except Exception as e:
            self.stats["errors"] += 1
            print(f"    ❌ Ошибка загрузки в {table_name}: {e}")
            raise e # ВАЖНО: Пробрасываем ошибку, чтобы сработал Adaptive Retry в главном цикле
    
    def _sync_simple_list(self, entity_name, config, full_sync):
        """Для капризных справочников без пагинации (412 error)"""
        print(f"  📥 Загрузка простым списком (без limit)...")
        try:
             # Просто запрашиваем без параметров
             data = self._api_get(config["endpoint"]) 
             rows = data.get("rows", [])
             if rows:
                 # Для simple list всегда полный релоад
                 self.upsert_to_bigquery(config["table"], rows, full_sync=True)
                 print(f"    ✅ Загружено {len(rows)} записей")
        except Exception as e:
            print(f"    ❌ Ошибка простой загрузки: {e}")

    def sync_entity(self, entity_name: str, config: dict, full_sync: bool = False):
        """Синхронизация одной сущности с пакетной записью в BigQuery"""
        ru_name = ENTITY_NAMES.get(entity_name, "Прочие данные")
        
        print(f"\n{'='*50}")
        print(f"📦 {entity_name}  >>>  {ru_name}")
        print(f"{'='*50}")
        
        # Специальная обработка для сущностей, которые не любят пагинацию (412 error)
        if entity_name in ["productionstageschema", "productionstage"]:
             self._sync_simple_list(entity_name, config, full_sync)
             return

        # Инициализация
        endpoint = config["endpoint"]
        table_name = config["table"]
        use_full_sync = full_sync or config.get("no_filter", False)
        
        # Если полная синхронизация - сначала чистим таблицу
        if use_full_sync:
             print("  🧹 Полная перезапись: удаляем старые данные...")
             full_table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
             self.bq_client.delete_table(full_table_id, not_found_ok=True)
             
             if config.get("has_positions"):
                 self.bq_client.delete_table(f"{PROJECT_ID}.{DATASET_ID}.{config['positions_table']}", not_found_ok=True)
             if config.get("sub_tables"):
                 for sub in config["sub_tables"]:
                     self.bq_client.delete_table(f"{PROJECT_ID}.{DATASET_ID}.{sub['table']}", not_found_ok=True)

        # Фильтр обновлений
        filter_param = None
        filter_field = config.get("filter_field", "updated") # По умолчанию updated, но может быть moment

        if not use_full_sync:
            last_sync = self._get_last_sync(entity_name)
            print(f"  📥 Инкрементально ({filter_field}>={last_sync})...")
            filter_param = f"{filter_field}>={last_sync}"
        else:
            print(f"  📥 Полная загрузка...")
        
        # ЦИКЛ ЗАГРУЗКИ (PAGINATION LOOP)
        offset = 0
        limit = 100 if config.get("expand") else 1000 # Начальный лимит
        max_limit = limit # Запоминаем максимальный
        success_streak = 0
        total_fetched = 0
        
        while True:
            params = {
                "limit": limit,
                "offset": offset
            }
            if not config.get("no_filter"):
                params["order"] = f"{filter_field},asc"
            if filter_param:
                params["filter"] = filter_param
            if "expand" in config:
                params["expand"] = config["expand"]
            
            try:
                # 1. Запрос к API
                data = self._api_get(endpoint, params)
                rows = data.get("rows", [])
                
                if not rows:
                    if total_fetched == 0:
                        print("  Нет новых данных")
                    break
                
                # 2. Обработка и запись ТЕКУЩЕГО ПАКЕТА
                count = len(rows)
                total_fetched += count
                print(f"    Процессинг пакета {offset}-{offset+count} ({count} шт)...")
                
                # Пишем основной пакет (всегда инкрементально upsert, т.к. полное удаление уже было)
                self.upsert_to_bigquery(table_name, rows, full_sync=False)
                
                # 3. Обработка позиций (Positions)
                if config.get("has_positions"):
                    all_positions = []
                    for row in rows:
                        # Если expand
                        if config.get("expand") == "positions" and "positions" in row:
                             pos_data = row["positions"]
                             if "rows" in pos_data:
                                 items = pos_data["rows"]
                                 for item in items: item["entity_id"] = row["id"]
                                 all_positions.extend(items)
                                 continue
                        # Fallback
                        try:
                            items = self.fetch_positions(row["id"], config["endpoint"])
                            all_positions.extend(items)
                        except Exception as e:
                            print(f"      ⚠️ Ошибка fetching positions для {row.get('id')}: {e}")

                    if all_positions:
                        self.upsert_to_bigquery(config["positions_table"], all_positions, full_sync=False)

                # 4. Обработка SubTables
                if config.get("sub_tables"):
                    for sub in config["sub_tables"]:
                         sub_endpoint_name = sub["endpoint"]
                         sub_table = sub["table"]
                         print(f"  📋 Загрузка {sub_endpoint_name} ({sub_table})...")
                         
                         sub_items = []
                         for i, row in enumerate(rows):
                             # ОПТИМИЗАЦИЯ: Если есть expand и данные пришли сразу
                             if sub_endpoint_name in row and isinstance(row[sub_endpoint_name], dict) and "rows" in row[sub_endpoint_name]:
                                 items = row[sub_endpoint_name]["rows"]
                                 for item in items: item["entity_id"] = row["id"]
                                 sub_items.extend(items)
                                 continue

                             # Иначе fallback (медленный)
                             # Печатаем прогресс каждые 10 записей (только если fallback)
                             if i % 10 == 0:
                                 print(f"    ⏳ {sub['endpoint']}: {i}/{len(rows)}...", end="\r")
                             try:
                                 items = self.fetch_positions(row["id"], config["endpoint"], suffix=f"/{sub['endpoint']}")
                                 sub_items.extend(items)
                             except: pass
                         if sub_items:
                             self.upsert_to_bigquery(sub["table"], sub_items, full_sync=False)

                # 5. Обновляем курсор Last Sync
                if rows and not use_full_sync:
                     # Берем поле для курсора (updated или moment)
                     if filter_field in rows[-1]:
                         last_val = rows[-1][filter_field]
                         self._set_last_sync(entity_name, last_val)

                # 6. Следующая страница
                success_streak += 1
                if success_streak >= 5 and limit < max_limit:
                    limit = min(limit * 2, max_limit)
                    print(f"  📈 Стабильно! Повышаем limit до {limit}")
                    success_streak = 0
                
                if len(rows) < limit:
                    break # Конец данных
                
                offset += limit
                
            except Exception as e:
                success_streak = 0
                # Adaptive logic
                print(f"  ⚠️ Ошибка в цикле sync: {e}")
                if limit > 10:
                    limit = int(limit / 2)
                    print(f"  📉 Снижаем limit до {limit}")
                    time.sleep(2)
                    continue
                else:
                    raise e
    
    def test_connection(self) -> bool:
        """Проверка соединения с API"""
        print("🔗 Проверка соединения с МойСклад API...")
        try:
            data = self._api_get("/entity/employee", {"limit": 1})
            if "rows" in data:
                print("✅ Соединение успешно!")
                return True
        except Exception as e:
            print(f"❌ Ошибка соединения: {e}")
            return False
        return False
    
    def test_filter_production(self):
        """Тест фильтра по дате для productionstagecompletion"""
        print("\n🧪 Тестирование фильтра MOMENT для productionstagecompletion...")
        endpoint = "/entity/productionstagecompletion"
        # Пробуем фильтр по moment (дата документа)
        params = {
            "limit": 1,
            "filter": "moment>=2024-01-01 00:00:00"
        }
        try:
            print(f"  GET {endpoint} ? {params}")
            data = self._api_get(endpoint, params)
            rows = data.get("rows", [])
            print(f"  ✅ Успех! Фильтр по moment работает. Найдено записей: {len(rows)}")
            if rows:
                print(f"  Пример moment: {rows[0].get('moment')}")
            return True
        except Exception as e:
            print(f"  ❌ Фильтр moment не поддерживается: {e}")
            return False

    def verify_and_get_failed(self, silent: bool = False) -> list:
        """Сверка данных. Возвращает список сущностей с расхождениями."""
        # Дата начала "частичной" синхронизации (чтобы не сравнивать с веками)
        SYNC_START_DATE = "2025-01-01 00:00:00"
        
        if not silent:
            print(f"\n⚖️ ЗАПУСК СВЕРКИ ДАННЫХ (Smart Check)...")
            print(f"{'ENTITY':<30} | {'MS':<8} | {'BQ':<8} | {'STATUS':<5}")
            print("-" * 70)
        
        # Проверяем ВСЕ сущности из конфигурации
        TO_CHECK = {}
        for name, config in ENTITIES.items():
            TO_CHECK[name] = config
        
        failed_entities = []
        
        for entity_name, config in TO_CHECK.items():
            table = config["table"]
            filter_field = config.get("filter_field", "updated")
            no_filter = config.get("no_filter", False)
            
            # СПЕЦИАЛЬНАЯ ЛОГИКА ДАТ:
            if entity_name == "productionstagecompletion":
                check_date = "2025-01-01 00:00:00"
            else:
                check_date = "2000-01-01 00:00:00"

            # 1. MoySklad Count (Filtered)
            try:
                if no_filter:
                    ms_resp = self._api_get(f"/entity/{entity_name}", {"limit": 1})
                    ms_count = ms_resp["meta"]["size"]
                else:
                    ms_resp = self._api_get(f"/entity/{entity_name}", {
                        "limit": 1,
                        "filter": f"{filter_field}>={check_date}"
                    })
                    ms_count = ms_resp["meta"]["size"]
            except Exception as e:
                ms_count = -1
            
            # 2. BigQuery Count (Filtered)
            try:
                if no_filter:
                    query = f"SELECT COUNT(*) as count FROM `{PROJECT_ID}.{DATASET_ID}.{table}`"
                else:
                    bq_field = filter_field
                    query = f"SELECT COUNT(*) as count FROM `{PROJECT_ID}.{DATASET_ID}.{table}` WHERE {bq_field} >= '{check_date}'"
                    
                res = list(self.bq_client.query(query).result())
                bq_count = res[0].count
            except: bq_count = -1
            
            # 3. Compare
            diff = ms_count - bq_count
            
            # Логика "Проблемы":
            is_failed = False
            
            # 1. Если таблицы нет в BQ (-1) -> ТОЧНО грузим (создаем), НО ТОЛЬКО ЕСЛИ данные есть в МС
            if bq_count == -1:
                if ms_count > 0:
                    is_failed = True
            # 2. Если разница > 100 -> грузим
            elif abs(diff) > 100 and ms_count != -1:
                 is_failed = True
            
            status = "✅" if not is_failed else "❌"
            if not silent:
                print(f"{entity_name:<30} | {ms_count:<8} | {bq_count:<8} | {status} {diff}")
            
            if is_failed:
                failed_entities.append(entity_name)
            
        if not silent:
            print("-" * 70)
            if failed_entities:
                print(f"⚠️ Найдено расхождений в {len(failed_entities)} таблицах.")
            else:
                print("✅ Все ключевые таблицы синхронизированы.")
            print("="*60)
            
        return failed_entities

    def reset_cursor(self, entity_name: str):
        """Сброс курсора синхронизации в прошлое (для полного перезапуска с чекпоинтами)"""
        # Сбрасываем в начало 2000 года (для полной истории), 
        # КРОМЕ productionstagecompletion (там берем только 2025)
        if entity_name == "productionstagecompletion":
             new_cursor = "2025-01-01 00:00:00.000"
        else:
             new_cursor = "2000-01-01 00:00:00.000"
             
        self.sync_state[entity_name] = new_cursor
        self._save_sync_state()
        print(f"  🔄 Курсор для {entity_name} сброшен в {new_cursor}")

    def run(self, entities: list = None, full_sync: bool = False):
        """
        Запуск синхронизации
        """
        if entities is None:
            # Default: sync ALL (except explicit full sync ones if incremental)
            entities = list(ENTITIES.keys())
        
        # Filter entities based on config
        to_sync = {k: v for k, v in ENTITIES.items() if k in entities}
        
        print(f"🚀 Старт синхронизации {len(to_sync)} сущностей...")
        
        for name, config in to_sync.items():
            try:
                # Определяем тип синхронизации
                # Если передан full_sync=True -> принудительно полный
                # Если в конфиге no_filter=True -> всегда полный (справочники)
                is_no_filter = config.get("no_filter", False)
                do_full = full_sync or is_no_filter
                
                self.sync_entity(name, config, full_sync=do_full)
            except requests.exceptions.HTTPError as e:
                # 412 Precondition Failed -> Специфическая ошибка МойСклад для некоторых сущностей (не поддерживают метод)
                if e.response.status_code == 412:
                    print(f"⚠️ Ошибка 412 (Precondition Failed) для {name}. Вероятно, сущность не поддерживает прямой запрос списка. Пропускаем.")
                    # НЕ увеличиваем счетчик ошибок, чтобы не вызывать бесконечный ретрай
                else:
                    print(f"❌ Ошибка HTTP {name}: {e}")
                    self.stats["errors"] += 1
            except Exception as e:
                print(f"❌ Ошибка синхронизации {name}: {e}")
                self.stats["errors"] += 1

def main():
    import argparse
    import os
    import time

    parser = argparse.ArgumentParser()
    parser.add_argument("--test-filter", action="store_true", help="Test logic for production filter")
    parser.add_argument("--verify", action="store_true", help="Only verify counts")
    parser.add_argument("--smart", action="store_true", help="Smart Mode: Verify then Sync Failed")
    args = parser.parse_args()
    
    token = os.getenv("MOYSKLAD_TOKEN")
    if not token:
        print("Введите токен МойСклад API:")
        token = getpass("Token: ")
    
    if not token:
        print("❌ Токен не введён, выход.")
        return
    
    syncer = MoySkladSync(token)
    
    if args.test_filter:
        syncer.test_filter_production()
        return

    if args.verify:
        syncer.verify_and_get_failed()
        return

    # UPDATED SMART MODE LOGIC
    if args.smart:
        print("\n🧠 ВКЛЮЧЕН SMART-РЕЖИМ")
        
        # 1. Цикл восстановления (Resumable Repair Loop)
        max_retries = 10
        attempt = 0
        
        while attempt < max_retries:
            attempt += 1
            print(f"\n🔄 Попытка проверки и синхронизации #{attempt}...")
            
            # Проверям, что сломано (silent=True чтобы не спамить в цикле если не первый раз)
            failed = syncer.verify_and_get_failed(silent=(attempt > 1))
            
            if not failed:
                print("✅ Восстановление завершено! Все расхождения устранены.")
                break
            
            print(f"⚠️ Осталось {len(failed)} проблемных сущностей: {failed}")
            
            # Если это первая попытка - сбрасываем курсор для чистоты (но теперь это необязательно, 
            # т.к. мы хотим докачать. Reset делаем только если курсора НЕТ или он в будущем?)
            # Нет, reset_cursor мы уже делали. Если мы в цикле, значит мы хотим ПРОДОЛЖИТЬ.
            # Если мы каждый раз будем reset_cursor, мы будем топтаться на месте (2025-01-01).
            # Поэтому reset_cursor делаем ТОЛЬКО если курсор "пустой" или "далеко" (логика в main не знает этого).
            # Давайте сделаем проще: В первый раз (attempt=1) - сброс. Дальше - просто run.
            
            if attempt == 1:
                print(f"🚀 (1/2) Восстановление {len(failed)} сущностей (Resumable Repair). Сброс курсора...")
                for entity in failed:
                    syncer.reset_cursor(entity)
            else:
                 print(f"🚀 Продолжаем догрузку {len(failed)} сущностей...")
            
            # Запускаем инкрементально
            syncer.run(entities=failed, full_sync=False)
            
            # Если были ошибки (скрипт не дошел до конца), цикл повторится и снова проверит count.
            if syncer.stats["errors"] > 0:
                 print(f"⚠️ В этом проходе были ошибки ({syncer.stats['errors']}). Перезапуск...")
                 syncer.stats["errors"] = 0 # Сброс счетчика
                 time.sleep(5) # Пауза перед рестартом
            else:
                 # Если ошибок не было, но failed все еще есть? Значит просто не докачали?
                 pass
        
        if attempt >= max_retries:
            print("❌ Превышен лимит попыток восстановления.")
            
        # 2. Обновляем остальное
        all_entities = list(ENTITIES.keys())
        failed = syncer.verify_and_get_failed(silent=True) # Check final state
        healthy = [e for e in all_entities if e not in failed]
        
        if healthy:
            print(f"🚀 (2/2) Инкрементальное обновление {len(healthy)} остальных сущностей...")
            syncer.run(entities=healthy, full_sync=False)
            
        print("\n✅ Smart-синхронизация завершена полностью.")
        return
        
    syncer.run(full_sync=False)  # Всегда incremental, но для новых full автоматически


if __name__ == "__main__":
    import sys
    no_pause = "--no-pause" in sys.argv
    
    try:
        main()
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n" + "="*50)
        if not no_pause:
            input("Нажмите Enter для выхода...")
