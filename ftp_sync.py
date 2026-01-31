"""
FTP Sync and Data Processing Script for doors.kg Analytics
Synchronizes Excel files from FTP and processes them for analytics dashboard
"""

import os
import subprocess
from pathlib import Path
import zipfile
import pandas as pd
import json
from datetime import datetime

# Configuration
FTP_SERVER = "semarain.beget.tech"
FTP_USER = "semarain_antigrav"
FTP_PASS = "UVF%fZEn3lLD"

BASE_DIR = Path("e:/AG/Big Query Da analytic")
FTP_DATA_DIR = BASE_DIR / "ftp_data"
FIXED_DATA_DIR = BASE_DIR / "ftp_data_fixed"
OUTPUT_DIR = BASE_DIR / "analytics_output"

# Files to sync
FTP_FILES = [
    "Otchet_product.xlsx",
    "Otchet_product_transit.xlsx",
    "brands_cost_price.xlsx",
    "cash_flow.xlsx",
    "china_doors_almaty.xlsx",
    "debtor_by_curator.xlsx",
    "debtors.xlsx",
    "in_transit.xlsx",
    "inc_exp_report.xlsx",
    "kontragents_24month.xlsx",
    "receipt_24month.xlsx",
    "receipts_compare_prices.xlsx",
    "receipts_register.xlsx",
    "reserved_for_kkg.xlsx",
    "rest_aidkit.xlsx",
    "sales_by_docs.xlsx",
    "sales_by_factory.xlsx",
    "settlements_supervisors.xlsx",
    "settlements_supervisors_month.xlsx",
]


def sync_ftp():
    """Download all files from FTP server"""
    FTP_DATA_DIR.mkdir(exist_ok=True)
    
    print("=== Syncing FTP files ===")
    for filename in FTP_FILES:
        local_path = FTP_DATA_DIR / filename
        ftp_url = f"ftp://{FTP_SERVER}/{filename}"
        
        print(f"Downloading: {filename}")
        cmd = f'curl.exe -u "{FTP_USER}:{FTP_PASS}" "{ftp_url}" -o "{local_path}"'
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        if result.returncode != 0:
            print(f"  ERROR: {result.stderr.decode()}")
        else:
            size_kb = local_path.stat().st_size / 1024
            print(f"  OK ({size_kb:.1f} KB)")
    
    print("FTP sync complete!")


def fix_xlsx_files():
    """Fix SharedStrings.xml casing issue in Excel files"""
    FIXED_DATA_DIR.mkdir(exist_ok=True)
    
    print("\n=== Fixing Excel files ===")
    for file_path in FTP_DATA_DIR.glob("*.xlsx"):
        dst_path = FIXED_DATA_DIR / file_path.name
        print(f"Fixing: {file_path.name}")
        
        try:
            with zipfile.ZipFile(file_path, 'r') as zin:
                with zipfile.ZipFile(dst_path, 'w', zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.namelist():
                        data = zin.read(item)
                        # Fix the casing issue
                        if item == 'xl/SharedStrings.xml':
                            zout.writestr('xl/sharedStrings.xml', data)
                        else:
                            zout.writestr(item, data)
            print(f"  OK -> {dst_path.name}")
        except Exception as e:
            print(f"  ERROR: {e}")
    
    print("Fix complete!")


def read_excel_safe(file_path, skip_rows=0):
    """Safely read Excel file with proper settings"""
    try:
        df = pd.read_excel(file_path, sheet_name=0, skiprows=skip_rows)
        return df
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None


def process_kontragents():
    """Process kontragents_24month.xlsx for contractor analytics"""
    file_path = FIXED_DATA_DIR / "kontragents_24month.xlsx"
    print(f"\n=== Processing kontragents_24month.xlsx ===")
    
    df = read_excel_safe(file_path, skip_rows=4)
    if df is None:
        return None
    
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print(f"Columns: {list(df.columns)[:10]}...")
    
    return df


def process_sales():
    """Process sales_by_docs.xlsx for sales analytics"""
    file_path = FIXED_DATA_DIR / "sales_by_docs.xlsx"
    print(f"\n=== Processing sales_by_docs.xlsx ===")
    
    df = read_excel_safe(file_path, skip_rows=4)
    if df is None:
        return None
    
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print(f"Columns: {list(df.columns)[:10]}...")
    
    return df


def process_products():
    """Process Otchet_product.xlsx for product analytics"""
    file_path = FIXED_DATA_DIR / "Otchet_product.xlsx"
    print(f"\n=== Processing Otchet_product.xlsx ===")
    
    df = read_excel_safe(file_path, skip_rows=4)
    if df is None:
        return None
    
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print(f"Columns: {list(df.columns)[:10]}...")
    
    return df


def generate_analytics_json():
    """Generate JSON data for web dashboard"""
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    print("\n=== Generating analytics JSON ===")
    
    # Process all data sources
    kontragents_df = process_kontragents()
    sales_df = process_sales()
    products_df = process_products()
    
    analytics = {
        "generated_at": datetime.now().isoformat(),
        "kontragents": {
            "count": len(kontragents_df) if kontragents_df is not None else 0,
            "columns": list(kontragents_df.columns) if kontragents_df is not None else []
        },
        "sales": {
            "count": len(sales_df) if sales_df is not None else 0,
            "columns": list(sales_df.columns) if sales_df is not None else []
        },
        "products": {
            "count": len(products_df) if products_df is not None else 0,
            "columns": list(products_df.columns) if products_df is not None else []
        }
    }
    
    output_file = OUTPUT_DIR / "analytics_meta.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(analytics, f, ensure_ascii=False, indent=2)
    
    print(f"Saved to: {output_file}")
    return analytics


def main():
    """Main entry point"""
    print("=" * 60)
    print("FTP Analytics Pipeline - doors.kg")
    print("=" * 60)
    
    # Step 1: Sync FTP (optional - files already downloaded)
    # sync_ftp()
    
    # Step 2: Fix Excel files (optional - already fixed)
    # fix_xlsx_files()
    
    # Step 3: Generate analytics
    analytics = generate_analytics_json()
    
    print("\n" + "=" * 60)
    print("Pipeline complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
