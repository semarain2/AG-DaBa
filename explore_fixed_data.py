"""
Script to explore FTP data structure from fixed Excel files
"""
import pandas as pd
from pathlib import Path

FTP_DATA_DIR = Path("e:/AG/Big Query Da analytic/ftp_data_fixed")

def explore_excel_file(file_path):
    """Explore an Excel file and print its structure"""
    print(f"\n{'='*80}")
    print(f"FILE: {file_path.name}")
    print(f"Size: {file_path.stat().st_size / 1024:.1f} KB")
    print(f"{'='*80}")
    
    try:
        xl = pd.ExcelFile(file_path)
        print(f"Sheets: {xl.sheet_names}")
        
        for sheet in xl.sheet_names[:2]:  # First 2 sheets only
            df = pd.read_excel(file_path, sheet_name=sheet)
            print(f"\n--- Sheet: {sheet} ---")
            print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
            print(f"Columns: {list(df.columns)}")
            if len(df) > 0:
                print(f"\nFirst 3 rows:")
                print(df.head(3).to_string())
    except Exception as e:
        print(f"Error: {e}")

def main():
    excel_files = list(FTP_DATA_DIR.glob("*.xlsx"))
    print(f"Found {len(excel_files)} Excel files in {FTP_DATA_DIR}")
    
    for file_path in sorted(excel_files):
        explore_excel_file(file_path)

if __name__ == "__main__":
    main()
