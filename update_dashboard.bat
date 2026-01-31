@echo off
chcp 65001 >nul
echo ============================================
echo   ОБНОВЛЕНИЕ ДАШБОРДА
echo ============================================
echo.

cd /d "E:\AG\Big Query Da analytic"

echo [1/3] Синхронизация МойСклад...
py sync_moysklad.py --no-pause

echo.
echo [2/3] Обновление данных дашборда...
py fetch_bigquery_dashboard.py
echo   - monthly_profit...
py monthly_profit.py
echo   - production_pipeline...
py fetch_production_pipeline.py
echo   - lost_profit...
py fetch_lost_profit.py

echo.
echo [3/3] Деплой на FTP...
py deploy_ftp.py

echo.
echo ============================================
echo   ГОТОВО!
echo ============================================
echo.
pause
