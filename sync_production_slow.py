"""
МЕДЛЕННАЯ синхронизация вложенных данных
========================================
Очень консервативный подход - минимум запросов, максимум пауз.
Для случаев когда API блокирует соединения.
"""

import requests
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from getpass import getpass
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
API_BASE = "https://api.moysklad.ru/api/remap/1.2"

# ОЧЕНЬ медленные настройки
REQUEST_DELAY = 0.5  # 500ms между запросами
BATCH_SIZE = 20      # Маленькие батчи
BATCH_PAUSE = 5      # 5 сек между батчами


class SlowNestedSync:
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json"
        }
        self.bq_client = self._init_bigquery()
        self.stats = {"fetched": 0, "errors": 0, "skipped": 0}
        
        # Файл для сохранения прогресса
        self.progress_file = Path("sync_progress.json")
        self.progress = self._load_progress()
    
    def _init_bigquery(self):
        creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    
    def _load_progress(self) -> dict:
        if self.progress_file.exists():
            with open(self.progress_file) as f:
                return json.load(f)
        return {"completed_ids": [], "all_products": []}
    
    def _save_progress(self):
        with open(self.progress_file, "w") as f:
            json.dump(self.progress, f)
    
    def _api_get(self, endpoint: str, params: dict = None, retry_count: int = 0) -> dict:
        url = f"{API_BASE}{endpoint}"
        max_retries = 10  # Много попыток
        
        try:
            time.sleep(REQUEST_DELAY)
            response = requests.get(url, headers=self.headers, params=params, timeout=120)
            response.raise_for_status()
            return response.json()
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError, ConnectionResetError) as e:
            if retry_count < max_retries:
                wait_time = 30 * (retry_count + 1)  # Долгие паузы: 30, 60, 90...
                print(f"\n  ⏳ Ошибка соединения, пауза {wait_time}с... (попытка {retry_count + 1}/{max_retries})")
                time.sleep(wait_time)
                return self._api_get(endpoint, params, retry_count + 1)
            raise
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                retry_after = int(response.headers.get("X-Lognex-Retry-After", 30000)) / 1000
                print(f"\n  ⏳ Rate limit! Пауза {retry_after + 10:.0f}с...")
                time.sleep(retry_after + 10)
                return self._api_get(endpoint, params, retry_count)
            if response.status_code == 404:
                return {"rows": []}
            raise
    
    def get_entity_ids_from_bq(self, table_name: str) -> list:
        query = f"""
        SELECT DISTINCT id 
        FROM `{PROJECT_ID}.{DATASET_ID}.{table_name}`
        WHERE id IS NOT NULL AND id != ''
        """
        result = self.bq_client.query(query).result()
        return [row.id for row in result]
    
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
            print(f"  Нет данных для {table_name}")
            return
        
        full_table = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
        transformed = [self.transform_for_bigquery(row) for row in rows]
        
        print(f"  Загрузка {len(transformed)} записей в {table_name}...")
        
        job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_TRUNCATE",
            autodetect=True
        )
        
        job = self.bq_client.load_table_from_json(transformed, full_table, job_config=job_config)
        job.result()
        print(f"  ✅ Загружено!")
    
    def sync_productiontask_products(self):
        """Загрузка products для productiontask"""
        print("\n" + "=" * 50)
        print("📦 PRODUCTIONTASK PRODUCTS")
        print("=" * 50)
        
        # Получаем все ID
        print("  Получаем ID из BigQuery...")
        all_ids = self.get_entity_ids_from_bq("brv_productiontask_full")
        print(f"  Всего: {len(all_ids)} заданий")
        
        # Пропускаем уже обработанные
        completed = set(self.progress.get("completed_ids", []))
        remaining_ids = [id for id in all_ids if id not in completed]
        print(f"  Уже обработано: {len(completed)}")
        print(f"  Осталось: {len(remaining_ids)}")
        
        if not remaining_ids:
            print("  Всё уже загружено!")
            return
        
        all_products = self.progress.get("all_products", [])
        
        print(f"\n  Начинаем загрузку (по {BATCH_SIZE} шт, пауза {BATCH_PAUSE}с)...")
        print(f"  ⚠️  Это займёт ~{len(remaining_ids) * 0.5 / 60:.0f} минут\n")
        
        for i, entity_id in enumerate(remaining_ids):
            endpoint = f"/entity/productiontask/{entity_id}/products"
            
            try:
                data = self._api_get(endpoint, {"limit": 1000})
                rows = data.get("rows", [])
                
                for row in rows:
                    row["parent_id"] = entity_id
                
                all_products.extend(rows)
                self.stats["fetched"] += len(rows)
                
                # Сохраняем прогресс
                self.progress["completed_ids"].append(entity_id)
                self.progress["all_products"] = all_products
                
                # Каждые 100 - сохраняем в файл
                if (i + 1) % 100 == 0:
                    self._save_progress()
                
            except Exception as e:
                self.stats["errors"] += 1
                print(f"  ⚠ Ошибка {entity_id}: {e}")
            
            # Прогресс
            processed = len(completed) + i + 1
            if (i + 1) % BATCH_SIZE == 0:
                print(f"  [{processed}/{len(all_ids)}] Получено {len(all_products)} products, пауза {BATCH_PAUSE}с...")
                time.sleep(BATCH_PAUSE)
        
        # Финальное сохранение
        self._save_progress()
        print(f"\n  ✓ Всего получено {len(all_products)} products")
        
        if all_products:
            self.save_to_bigquery("brv_productiontask_products", all_products)
            
            # Очищаем прогресс после успешной загрузки
            self.progress = {"completed_ids": [], "all_products": []}
            self._save_progress()
    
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
        print("🐢 МЕДЛЕННАЯ СИНХРОНИЗАЦИЯ (защита от блокировки)")
        print(f"{'=' * 60}")
        
        start_time = time.time()
        
        self.sync_productiontask_products()
        
        elapsed = time.time() - start_time
        print(f"\n{'=' * 60}")
        print("✅ ЗАВЕРШЕНО")
        print(f"   Время: {elapsed/60:.1f} мин")
        print(f"   Получено: {self.stats['fetched']}")
        print(f"   Ошибок: {self.stats['errors']}")
        print(f"{'=' * 60}")


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║     🐢 МЕДЛЕННАЯ СИНХРОНИЗАЦИЯ PRODUCTS                      ║
║     Защита от блокировки API                                 ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    token = getpass("Token: ")
    if not token:
        return
    
    syncer = SlowNestedSync(token)
    syncer.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Прервано. Прогресс сохранён в sync_progress.json")
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nEnter для выхода...")
