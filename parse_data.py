"""
Detailed data parser for FTP Excel files
Extracts and normalizes data for the analytics dashboard
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
import numpy as np

BASE_DIR = Path("e:/AG/Big Query Da analytic")
FIXED_DATA_DIR = BASE_DIR / "ftp_data_fixed"
OUTPUT_DIR = BASE_DIR / "analytics_output"
OUTPUT_DIR.mkdir(exist_ok=True)


def clean_column_name(name):
    """Clean column names from Excel"""
    if pd.isna(name):
        return None
    name = str(name).strip()
    name = name.replace('\n', ' ').replace('\r', '')
    return name


def parse_kontragents():
    """Parse kontragents_24month.xlsx - main contractor data"""
    file_path = FIXED_DATA_DIR / "kontragents_24month.xlsx"
    print("Parsing kontragents_24month.xlsx...")
    
    # Read raw to understand structure
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, nrows=10)
    print("First 10 rows (structure check):")
    for i, row in df_raw.iterrows():
        non_null = [str(x)[:30] for x in row if pd.notna(x)][:5]
        print(f"  Row {i}: {non_null}")
    
    # Now read with header detection
    df = pd.read_excel(file_path, sheet_name=0, skiprows=5)
    print(f"\nLoaded {len(df)} rows, {len(df.columns)} columns")
    
    # Clean column names
    df.columns = [clean_column_name(c) or f"col_{i}" for i, c in enumerate(df.columns)]
    print(f"Columns: {list(df.columns)[:15]}")
    
    # Show sample data
    print("\nSample data (first 3 rows, first 10 columns):")
    print(df.iloc[:3, :10].to_string())
    
    return df


def parse_sales():
    """Parse sales_by_docs.xlsx - sales by documents"""
    file_path = FIXED_DATA_DIR / "sales_by_docs.xlsx"
    print("\n" + "="*60)
    print("Parsing sales_by_docs.xlsx...")
    
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, nrows=10)
    print("First 10 rows (structure check):")
    for i, row in df_raw.iterrows():
        non_null = [str(x)[:30] for x in row if pd.notna(x)][:5]
        print(f"  Row {i}: {non_null}")
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=5)
    print(f"\nLoaded {len(df)} rows, {len(df.columns)} columns")
    
    df.columns = [clean_column_name(c) or f"col_{i}" for i, c in enumerate(df.columns)]
    print(f"Columns: {list(df.columns)}")
    
    print("\nSample data (first 5 rows):")
    print(df.head().to_string())
    
    return df


def parse_products():
    """Parse Otchet_product.xlsx - product report"""
    file_path = FIXED_DATA_DIR / "Otchet_product.xlsx"
    print("\n" + "="*60)
    print("Parsing Otchet_product.xlsx...")
    
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, nrows=10)
    print("First 10 rows (structure check):")
    for i, row in df_raw.iterrows():
        non_null = [str(x)[:40] for x in row if pd.notna(x)][:5]
        print(f"  Row {i}: {non_null}")
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=5)
    print(f"\nLoaded {len(df)} rows, {len(df.columns)} columns")
    
    df.columns = [clean_column_name(c) or f"col_{i}" for i, c in enumerate(df.columns)]
    print(f"Columns (first 15): {list(df.columns)[:15]}")
    
    print("\nSample data (first 3 rows, first 10 columns):")
    print(df.iloc[:3, :10].to_string())
    
    return df


def parse_debtors():
    """Parse debtors.xlsx - debtor data"""
    file_path = FIXED_DATA_DIR / "debtors.xlsx"
    print("\n" + "="*60)
    print("Parsing debtors.xlsx...")
    
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, nrows=10)
    print("First 10 rows (structure check):")
    for i, row in df_raw.iterrows():
        non_null = [str(x)[:40] for x in row if pd.notna(x)][:5]
        print(f"  Row {i}: {non_null}")
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=5)
    print(f"\nLoaded {len(df)} rows, {len(df.columns)} columns")
    
    return df


def parse_cash_flow():
    """Parse cash_flow.xlsx - cash flow data"""
    file_path = FIXED_DATA_DIR / "cash_flow.xlsx"
    print("\n" + "="*60)
    print("Parsing cash_flow.xlsx...")
    
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, nrows=15)
    print("First 15 rows (structure check):")
    for i, row in df_raw.iterrows():
        non_null = [str(x)[:40] for x in row if pd.notna(x)][:5]
        print(f"  Row {i}: {non_null}")
    
    return None


def main():
    print("="*60)
    print("FTP Data Parser - Detailed Analysis")
    print("="*60)
    
    kontragents = parse_kontragents()
    sales = parse_sales()
    products = parse_products()
    debtors = parse_debtors()
    cash_flow = parse_cash_flow()
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Kontragents: {len(kontragents) if kontragents is not None else 0} rows")
    print(f"Sales: {len(sales) if sales is not None else 0} rows")
    print(f"Products: {len(products) if products is not None else 0} rows")
    print(f"Debtors: {len(debtors) if debtors is not None else 0} rows")


if __name__ == "__main__":
    main()
