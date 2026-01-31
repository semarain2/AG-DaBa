"""
Script to explore FTP data structure from Excel files
"""
import pandas as pd
import os
from pathlib import Path

# FTP data directory
FTP_DATA_DIR = Path("e:/AG/Big Query Da analytic/ftp_data")

def explore_excel_file(file_path):
    """Explore an Excel file and print its structure"""
    print(f"\n{'='*80}")
    print(f"FILE: {file_path.name}")
    print(f"Size: {file_path.stat().st_size / 1024:.1f} KB")
    print(f"{'='*80}")
    
    try:
        # Get all sheet names
        xl = pd.ExcelFile(file_path)
        print(f"\nSheets: {xl.sheet_names}")
        
        for sheet in xl.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet)
            print(f"\n--- Sheet: {sheet} ---")
            print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
            print(f"\nColumns: {list(df.columns)}")
            print(f"\nFirst 5 rows:")
            print(df.head().to_string())
            print(f"\nData types:")
            print(df.dtypes.to_string())
    except Exception as e:
        print(f"Error reading file: {e}")

def main():
    # Get all Excel files
    excel_files = list(FTP_DATA_DIR.glob("*.xlsx"))
    print(f"Found {len(excel_files)} Excel files in {FTP_DATA_DIR}")
    
    for file_path in sorted(excel_files):
        explore_excel_file(file_path)

if __name__ == "__main__":
    main()
