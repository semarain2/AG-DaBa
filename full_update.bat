@echo off
chcp 65001 >nul
echo ============================================
echo   ПОЛНОЕ ОБНОВЛЕНИЕ ВСЕХ ДАННЫХ
echo ============================================
echo.

cd /d "E:\AG\Big Query Da analytic"

echo [1/8] Синхронизация МойСклад (Продажи)...
py sync_moysklad.py --no-pause

echo.
echo [2/8] Синхронизация Остатков (Snapshot)...
py sync_assortment.py

echo.
echo [3/8] Расчет основных метрик...
py fetch_bigquery_dashboard.py

echo.
echo [4/8] Расчет прибыли по месяцам...
py monthly_profit.py

echo.
echo [5/8] Данные производственного конвейера...
py fetch_production_pipeline.py

echo.
echo [6/8] Анализ упущенной прибыли...
py fetch_lost_profit.py

echo.
echo [7/8] Расчет ПЛАНА ПРОИЗВОДСТВА...
py calculate_production_plan.py

echo.
echo [8/8] Деплой на FTP...
py deploy_ftp.py

echo.
echo ============================================
echo   ВСЕ ДАННЫЕ ОБНОВЛЕНЫ И ЗАГРУЖЕНЫ!
echo ============================================
echo.
pause
