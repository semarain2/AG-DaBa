# -*- coding: utf-8 -*-
"""Read production plan sheet"""
import pandas as pd
import sys
sys.stdout.reconfigure(encoding='utf-8')

file_path = r"e:\AG\Big Query Da analytic\excel\★ Да рентабельность.xlsx"

print("=" * 70)
print("SHEET: 'план шт 26' - Production Plan for 2026")
print("=" * 70)
try:
    df = pd.read_excel(file_path, sheet_name='план шт 26')
    # Remove completely empty rows
    df = df.dropna(how='all')
    print(df.to_string())
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 70)
print("SHEET: 'продаж шт' - Sales quantity data")
print("=" * 70)
try:
    df = pd.read_excel(file_path, sheet_name='продаж шт')
    df = df.dropna(how='all')
    print(df.to_string())
except Exception as e:
    print(f"Error: {e}")
