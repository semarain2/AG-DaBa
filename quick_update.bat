@echo off
chcp 65001 >nul
echo ============================================
echo   ОБНОВЛЕНИЕ ДАШБОРДА (без синхронизации)
echo ============================================
echo.

cd /d "E:\AG\Big Query Da analytic"

echo [1/2] Обновление данных дашборда...
py fetch_bigquery_dashboard.py

echo.
echo [2/2] Деплой на FTP...
py deploy_ftp.py

echo.
echo ============================================
echo   ГОТОВО!
echo ============================================
echo.
pause
