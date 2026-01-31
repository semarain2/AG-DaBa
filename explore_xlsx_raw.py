"""
Script to explore FTP Excel files with multiple methods
"""
import os
from pathlib import Path
import zipfile

# FTP data directory
FTP_DATA_DIR = Path("e:/AG/Big Query Da analytic/ftp_data")

def explore_xlsx_structure(file_path):
    """Explore xlsx file structure as zip archive"""
    print(f"\n{'='*80}")
    print(f"FILE: {file_path.name}")
    print(f"Size: {file_path.stat().st_size / 1024:.1f} KB")
    print(f"{'='*80}")
    
    try:
        with zipfile.ZipFile(file_path, 'r') as z:
            print(f"ZIP contents: {z.namelist()}")
            
            # Try to read sheet1.xml
            for name in z.namelist():
                if 'sheet' in name.lower() and name.endswith('.xml'):
                    content = z.read(name).decode('utf-8', errors='ignore')[:2000]
                    print(f"\n{name}:\n{content[:1500]}...")
                    break
    except Exception as e:
        print(f"Error: {e}")

def main():
    excel_files = list(FTP_DATA_DIR.glob("*.xlsx"))
    print(f"Found {len(excel_files)} Excel files")
    
    # Just explore first file
    if excel_files:
        explore_xlsx_structure(excel_files[0])
        
if __name__ == "__main__":
    main()
