"""
Generate JSON data from FTP Excel files for web dashboard
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
import numpy as np

BASE_DIR = Path("e:/AG/Big Query Da analytic")
FIXED_DATA_DIR = BASE_DIR / "ftp_data_fixed"
OUTPUT_DIR = BASE_DIR / "ftp_dashboard"


def clean_value(val):
    """Convert numpy types to JSON-serializable types"""
    if pd.isna(val):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if isinstance(val, (datetime,)):
        return val.isoformat()
    if isinstance(val, pd.Timestamp):
        return val.isoformat()
    return val


def parse_kontragents():
    """Parse kontragents_24month.xlsx and extract contractor summary"""
    file_path = FIXED_DATA_DIR / "kontragents_24month.xlsx"
    
    # Skip header rows, read data
    df = pd.read_excel(file_path, sheet_name=0, skiprows=6, header=None)
    
    # Based on structure analysis:
    # Col 0: empty, Col 1: code, Col 2: name, cols 7+: monthly data
    
    contractors = []
    for idx, row in df.iterrows():
        if pd.isna(row[1]) or str(row[1]).startswith('!'):
            continue
        
        code = str(row[1]) if pd.notna(row[1]) else ""
        name = str(row[4]) if pd.notna(row[4]) else str(row[3]) if pd.notna(row[3]) else ""
        
        # Sum numeric values in monthly columns (cols 7-60)
        monthly_values = []
        for i in range(7, min(60, len(row))):
            val = row[i]
            if pd.notna(val) and isinstance(val, (int, float)):
                monthly_values.append(float(val))
        
        total = sum(monthly_values) if monthly_values else 0
        
        if code and total > 0:
            contractors.append({
                "code": code,
                "name": name[:50],
                "total": round(total, 2),
                "months_active": len([v for v in monthly_values if v > 0])
            })
    
    # Sort by total descending
    contractors.sort(key=lambda x: x["total"], reverse=True)
    return contractors[:200]  # Top 200


def parse_products():
    """Parse Otchet_product.xlsx for product data"""
    file_path = FIXED_DATA_DIR / "Otchet_product.xlsx"
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=6, header=None)
    
    products = []
    for idx, row in df.iterrows():
        if pd.isna(row[0]) and pd.isna(row[1]):
            continue
        
        name = str(row[5]) if pd.notna(row[5]) else str(row[0]) if pd.notna(row[0]) else ""
        
        # Sum numeric values
        monthly_values = []
        for i in range(7, min(46, len(row))):
            val = row[i]
            if pd.notna(val) and isinstance(val, (int, float)):
                monthly_values.append(float(val))
        
        total = sum(monthly_values) if monthly_values else 0
        
        if name and total > 0 and len(name) > 3:
            products.append({
                "name": name[:60],
                "total": round(total, 2),
                "months": len([v for v in monthly_values if v > 0])
            })
    
    products.sort(key=lambda x: x["total"], reverse=True)
    return products[:300]  # Top 300


def parse_debtors():
    """Parse debtors.xlsx for debtor data"""
    file_path = FIXED_DATA_DIR / "debtors.xlsx"
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=4, header=None)
    
    debtors = []
    current_debtor = None
    
    for idx, row in df.iterrows():
        name = str(row[0]) if pd.notna(row[0]) else ""
        
        # Skip empty rows
        if not name:
            continue
        
        # Check if this is a debtor header (has count in col 1)
        if pd.notna(row[1]) and isinstance(row[1], (int, float)):
            # This is a debtor summary row
            docs_count = int(row[1]) if pd.notna(row[1]) else 0
            date = str(row[2]) if pd.notna(row[2]) else ""
            days = int(row[3]) if pd.notna(row[3]) else 0
            amount = float(row[4]) if pd.notna(row[4]) else 0
            
            debtors.append({
                "name": name[:50],
                "docs": docs_count,
                "date": date,
                "days": days,
                "amount": round(amount, 2)
            })
    
    debtors.sort(key=lambda x: x["amount"], reverse=True)
    return debtors[:100]  # Top 100


def parse_cash_flow():
    """Parse cash_flow.xlsx"""
    file_path = FIXED_DATA_DIR / "cash_flow.xlsx"
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=6, header=None)
    
    categories = []
    for idx, row in df.iterrows():
        if pd.isna(row[0]):
            continue
        
        name = str(row[1]) if pd.notna(row[1]) else ""
        
        # Values in cols 2, 3, 4 for different periods
        val_2024 = float(row[2]) if pd.notna(row[2]) and isinstance(row[2], (int, float)) else 0
        val_2025_1 = float(row[3]) if pd.notna(row[3]) and isinstance(row[3], (int, float)) else 0
        val_2025_2 = float(row[4]) if pd.notna(row[4]) and isinstance(row[4], (int, float)) else 0
        
        if name and (val_2024 > 0 or val_2025_1 > 0 or val_2025_2 > 0):
            categories.append({
                "name": name[:40],
                "y2024": round(val_2024, 2),
                "y2025_h1": round(val_2025_1, 2),
                "y2025_h2": round(val_2025_2, 2)
            })
    
    return categories[:50]


def parse_sales():
    """Parse sales_by_docs.xlsx for sales data"""
    file_path = FIXED_DATA_DIR / "sales_by_docs.xlsx"
    
    df = pd.read_excel(file_path, sheet_name=0, skiprows=6, header=None)
    
    sales = []
    for idx, row in df.iterrows():
        doc_num = str(row[2]) if pd.notna(row[2]) else ""
        doc_name = str(row[3]) if pd.notna(row[3]) else ""
        amount = float(row[4]) if pd.notna(row[4]) and isinstance(row[4], (int, float)) else 0
        
        if doc_num.startswith("KKG-") and amount > 0:
            # Extract date from doc_name if possible
            sales.append({
                "doc": doc_num,
                "desc": doc_name[:60],
                "amount": round(amount, 2)
            })
    
    sales.sort(key=lambda x: x["amount"], reverse=True)
    return sales[:500]


def calculate_summary(contractors, products, debtors, sales):
    """Calculate dashboard summary metrics"""
    total_revenue = sum(c["total"] for c in contractors)
    total_debt = sum(d["amount"] for d in debtors)
    avg_check = total_revenue / len(sales) if sales else 0
    
    return {
        "total_revenue": round(total_revenue, 2),
        "total_debt": round(total_debt, 2),
        "avg_check": round(avg_check, 2),
        "contractors_count": len(contractors),
        "products_count": len(products),
        "debtors_count": len(debtors),
        "sales_count": len(sales),
        "updated_at": datetime.now().isoformat()
    }


def main():
    print("Generating dashboard data...")
    
    print("  Parsing contractors...")
    contractors = parse_kontragents()
    print(f"    -> {len(contractors)} contractors")
    
    print("  Parsing products...")
    products = parse_products()
    print(f"    -> {len(products)} products")
    
    print("  Parsing debtors...")
    debtors = parse_debtors()
    print(f"    -> {len(debtors)} debtors")
    
    print("  Parsing sales...")
    sales = parse_sales()
    print(f"    -> {len(sales)} sales")
    
    print("  Parsing cash flow...")
    cash_flow = parse_cash_flow()
    print(f"    -> {len(cash_flow)} categories")
    
    # Calculate summary
    summary = calculate_summary(contractors, products, debtors, sales)
    
    # Build final data structure
    dashboard_data = {
        "summary": summary,
        "contractors": contractors,
        "products": products,
        "debtors": debtors,
        "sales": sales,
        "cash_flow": cash_flow
    }
    
    # Save to JSON
    output_file = OUTPUT_DIR / "data.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(dashboard_data, f, ensure_ascii=False, indent=2)
    
    print(f"\nData saved to: {output_file}")
    print(f"Summary: {summary}")


if __name__ == "__main__":
    main()
