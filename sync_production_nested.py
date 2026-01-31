"""
Загрузка ТОЛЬКО вложенных данных (products, materials) для Production сущностей
===============================================================================
Основные таблицы (productiontask, productionstagecompletion) уже загружены.
Этот скрипт загружает только:
- productiontask/products  
- productionstagecompletion/materials
- productionstagecompletion/products

Запуск: python sync_production_nested.py
"""

import requests
import json
import time
from datetime import datetime, timezone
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

API_BASE = "https://api.moysklad.ru/api/remap/1.2"
REQUEST_DELAY = 0.15  # 150ms между запросами


class NestedDataSync:
    """Синхронизатор вложенных production данных"""
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json"
        }
        self.bq_client = self._init_bigquery()
        self.stats = {"fetched": 0, "errors": 0}
    
    def _init_bigquery(self):
        creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    
    def _api_get(self, endpoint: str, params: dict = None, retry_count: int = 0) -> dict:
        """GET запрос с retry"""
        url = f"{API_BASE}{endpoint}"
        max_retries = 5
        
        try:
            time.sleep(REQUEST_DELAY)
            response = requests.get(url, headers=self.headers, params=params, timeout=120)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            if retry_count < max_retries:
                wait_time = 15 * (retry_count + 1)
                print(f"  ⏳ Таймаут, ожидание {wait_time}с...")
                time.sleep(wait_time)
                return self._api_get(endpoint, params, retry_count + 1)
            raise
        except (requests.exceptions.ConnectionError, ConnectionResetError):
            if retry_count < max_retries:
                wait_time = 15 * (retry_count + 1)
                print(f"  🔄 Соединение разорвано, ожидание {wait_time}с...")
                time.sleep(wait_time)
                return self._api_get(endpoint, params, retry_count + 1)
            raise
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                retry_after = int(response.headers.get("X-Lognex-Retry-After", 10000)) / 1000
                print(f"  ⏳ Rate limit, ожидание {retry_after + 5:.0f}с...")
                time.sleep(retry_after + 5)
                return self._api_get(endpoint, params, retry_count)
            raise
    
    def get_entity_ids_from_bq(self, table_name: str) -> list:
        """Получить список ID из BigQuery таблицы"""
        query = f"""
        SELECT DISTINCT id 
        FROM `{PROJECT_ID}.{DATASET_ID}.{table_name}`
        WHERE id IS NOT NULL AND id != ''
        """
        print(f"  Получаем ID из {table_name}...")
        result = self.bq_client.query(query).result()
        ids = [row.id for row in result]
        print(f"  ✓ Найдено {len(ids)} записей")
        return ids
    
    def fetch_nested_for_ids(self, entity_ids: list, parent_endpoint: str, 
                              nested_endpoint: str, nested_name: str) -> list:
        """Получить вложенные данные для списка ID"""
        all_nested = []
        total = len(entity_ids)
        batch_size = 50
        
        for batch_start in range(0, total, batch_size):
            batch_end = min(batch_start + batch_size, total)
            batch_ids = entity_ids[batch_start:batch_end]
            
            for entity_id in batch_ids:
                endpoint = f"{parent_endpoint}/{entity_id}{nested_endpoint}"
                
                try:
                    data = self._api_get(endpoint, {"limit": 1000})
                    rows = data.get("rows", [])
                    
                    for row in rows:
                        row["parent_id"] = entity_id
                    
                    all_nested.extend(rows)
                    self.stats["fetched"] += len(rows)
                    
                except requests.exceptions.HTTPError as e:
                    if hasattr(e, 'response') and e.response.status_code == 404:
                        continue
                    self.stats["errors"] += 1
                except Exception as e:
                    self.stats["errors"] += 1
                    continue
            
            # Прогресс
            if batch_end % 500 == 0 or batch_end == total:
                print(f"    Обработано {batch_end}/{total} ({len(all_nested)} {nested_name})...")
            
            # Пауза между батчами
            if batch_end < total:
                time.sleep(2)  # 2 сек между батчами
        
        return all_nested
    
    def transform_for_bigquery(self, row: dict) -> dict:
        result = {
            "entity_id": row.get("id", row.get("parent_id", "")),
            "event_moment": datetime.now(timezone.utc).isoformat()
        }
        
        for key, value in row.items():
            if key in ('meta', 'files', 'attributes'):
                continue
            
            if key == "id":
                result["id"] = str(value) if value else ""
            elif isinstance(value, bool):
                result[key] = str(value).lower()
            elif isinstance(value, dict):
                if "meta" in value and "href" in value["meta"]:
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
    
    def save_to_bigquery(self, table_name: str, rows: list):
        if not rows:
            print(f"    Нет данных для {table_name}")
            return
        
        full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
        transformed = [self.transform_for_bigquery(row) for row in rows]
        
        print(f"    Загрузка {len(transformed)} записей в {table_name}...")
        
        try:
            job_config = bigquery.LoadJobConfig(
                write_disposition="WRITE_TRUNCATE",
                autodetect=True
            )
            
            job = self.bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
            job.result()
            print(f"    ✅ Загружено {len(transformed)} записей")
            
        except Exception as e:
            self.stats["errors"] += 1
            print(f"    ❌ Ошибка загрузки: {e}")
    
    def test_connection(self) -> bool:
        print("🔗 Проверка соединения...")
        try:
            data = self._api_get("/entity/employee", {"limit": 1})
            if "rows" in data:
                print("✅ Соединение успешно!")
                return True
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False
        return False
    
    def run(self):
        if not self.test_connection():
            return
        
        print(f"\n{'=' * 60}")
        print("🚀 ЗАГРУЗКА ВЛОЖЕННЫХ ДАННЫХ (products, materials)")
        print(f"{'=' * 60}")
        print("\n⚠️  Это займёт 30-60 минут. Не прерывайте.\n")
        
        start_time = time.time()
        
        # 1. Productiontask products
        print("\n" + "=" * 50)
        print("📦 PRODUCTIONTASK → PRODUCTS")
        print("=" * 50)
        
        task_ids = self.get_entity_ids_from_bq("brv_productiontask_full")
        if task_ids:
            products = self.fetch_nested_for_ids(
                task_ids, "/entity/productiontask", "/products", "products"
            )
            print(f"\n  ✓ Всего получено {len(products)} products")
            self.save_to_bigquery("brv_productiontask_products", products)
        
        # 2. Productionstagecompletion materials
        print("\n" + "=" * 50)
        print("📦 PRODUCTIONSTAGECOMPLETION → MATERIALS")
        print("=" * 50)
        
        # Сначала загружаем основные данные productionstagecompletion если нужно
        try:
            completion_ids = self.get_entity_ids_from_bq("brv_productionstagecompletion_full")
        except Exception:
            print("  ⚠ Таблица brv_productionstagecompletion_full не найдена")
            print("  📥 Загружаем основные данные...")
            
            # Загружаем основные данные
            all_completions = []
            offset = 0
            while True:
                data = self._api_get("/entity/productionstagecompletion", {"limit": 1000, "offset": offset})
                rows = data.get("rows", [])
                if not rows:
                    break
                all_completions.extend(rows)
                print(f"    Получено {len(all_completions)} записей...")
                if len(rows) < 1000:
                    break
                offset += 1000
            
            if all_completions:
                self.save_to_bigquery("brv_productionstagecompletion_full", all_completions)
                completion_ids = [c["id"] for c in all_completions]
            else:
                completion_ids = []
        
        if completion_ids:
            materials = self.fetch_nested_for_ids(
                completion_ids, "/entity/productionstagecompletion", "/materials", "materials"
            )
            print(f"\n  ✓ Всего получено {len(materials)} materials")
            self.save_to_bigquery("brv_productionstagecompletion_materials", materials)
        
        # 3. Productionstagecompletion products
        print("\n" + "=" * 50)
        print("📦 PRODUCTIONSTAGECOMPLETION → PRODUCTS")
        print("=" * 50)
        
        if completion_ids:
            products = self.fetch_nested_for_ids(
                completion_ids, "/entity/productionstagecompletion", "/products", "products"
            )
            print(f"\n  ✓ Всего получено {len(products)} products")
            self.save_to_bigquery("brv_productionstagecompletion_products", products)
        
        # Итоги
        elapsed = time.time() - start_time
        print(f"\n{'=' * 60}")
        print("✅ ЗАГРУЗКА ЗАВЕРШЕНА")
        print(f"   Время: {elapsed:.1f} сек ({elapsed/60:.1f} мин)")
        print(f"   Получено записей: {self.stats['fetched']}")
        print(f"   Ошибок: {self.stats['errors']}")
        print(f"{'=' * 60}")


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║     NESTED DATA SYNC: products + materials                   ║
║     (основные данные уже загружены)                          ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    print("Введите токен МойСклад API:")
    token = getpass("Token: ")
    
    if not token:
        print("❌ Токен не введён")
        return
    
    syncer = NestedDataSync(token)
    syncer.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Прервано пользователем")
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n" + "=" * 50)
        input("Нажмите Enter для выхода...")
