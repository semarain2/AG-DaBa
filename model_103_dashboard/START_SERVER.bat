@echo off
echo ========================================
echo   Запуск дашборда модели 103 Эмаль
echo ========================================
echo.

cd /d "e:\AG\Big Query Da analytic\model_103_dashboard"

echo 🌐 Запуск локального сервера на http://localhost:8103
echo    Нажмите Ctrl+C для остановки
echo.

python -m http.server 8103
