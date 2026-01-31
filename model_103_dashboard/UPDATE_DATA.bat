@echo off
echo ========================================
echo   Обновление данных модели 103 Эмаль
echo ========================================
echo.

cd /d "e:\AG\Big Query Da analytic"

echo 📥 Загрузка данных из BigQuery...
python fetch_model_103_data.py

echo.
echo ✅ Готово! Данные сохранены в model_103_dashboard\data
echo.
pause
