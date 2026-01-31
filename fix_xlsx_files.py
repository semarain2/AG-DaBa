"""
Script to fix Excel files with SharedStrings.xml case issue and read data
"""
import os
import shutil
from pathlib import Path
import zipfile
import tempfile

FTP_DATA_DIR = Path("e:/AG/Big Query Da analytic/ftp_data")
FIXED_DIR = Path("e:/AG/Big Query Da analytic/ftp_data_fixed")

def fix_xlsx_file(src_path, dst_path):
    """Fix SharedStrings.xml casing issue"""
    with zipfile.ZipFile(src_path, 'r') as zin:
        with zipfile.ZipFile(dst_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.namelist():
                data = zin.read(item)
                # Fix the casing issue
                if item == 'xl/SharedStrings.xml':
                    zout.writestr('xl/sharedStrings.xml', data)
                else:
                    zout.writestr(item, data)

def main():
    # Create fixed directory
    FIXED_DIR.mkdir(exist_ok=True)
    
    excel_files = list(FTP_DATA_DIR.glob("*.xlsx"))
    print(f"Found {len(excel_files)} Excel files")
    
    for file_path in excel_files:
        dst_path = FIXED_DIR / file_path.name
        print(f"Fixing: {file_path.name}")
        try:
            fix_xlsx_file(file_path, dst_path)
            print(f"  -> Saved to {dst_path}")
        except Exception as e:
            print(f"  -> Error: {e}")
    
    print(f"\nFixed files saved to: {FIXED_DIR}")

if __name__ == "__main__":
    main()
