"""
Production Plan Calculator v2.1
================================
Matches by product NAME (not href) for compatibility with rpt_prodazhi
"""
import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
from google.cloud import bigquery
from google.oauth2 import service_account
import re
import calendar

PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")
OUTPUT_FILE = Path("e:/AG/Big Query Da analytic/dashboard/data/production_plan.json")

SALES_LOOKBACK_DAYS = 90


def get_bq_client():
    credentials = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    return bigquery.Client(project=PROJECT_ID, credentials=credentials)


def fetch_sales_with_groups(client):
    """Fetch sales by product NAME (not href) with groups"""
    print("  Fetching sales data (last 90 days)...")
    
    cutoff = (datetime.now() - timedelta(days=SALES_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    
    query = f"""
    SELECT 
        naimenovanie_tovara as name,
        SUM(kolichestvo) as qty,
        SUM(summa) as revenue,
        MAX(gruppa1) as group1,
        MAX(gruppa2) as group2,
        MAX(gruppa3) as group3,
        MAX(gruppa4) as group4
    FROM `{PROJECT_ID}.{DATASET_ID}.rpt_prodazhi`
    WHERE data_documenta >= '{cutoff}'
      AND kolichestvo > 0
      AND naimenovanie_tovara IS NOT NULL
    GROUP BY naimenovanie_tovara
    """
    
    result = client.query(query).result()
    sales = {}
    for row in result:
        if row.name:
            name = row.name.strip()
            sales[name] = {
                "qty_90d": float(row.qty or 0),
                "revenue_90d": float(row.revenue or 0),
                "group1": row.group1 or "",
                "group2": row.group2 or "",
                "group3": row.group3 or "",
                "group4": row.group4 or ""
            }
    
    print(f"    Found {len(sales)} products with sales")
    return sales


def fetch_stock(client):
    """Fetch current stock, keyed by name"""
    print("  Fetching current stock...")
    
    query = f"""
    SELECT 
        id, name, code, article, type,
        stock, reserve, in_transit,
        size, color, sale_price, buy_price
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_assortment`
    WHERE type IN ('product', 'variant')
      AND stock IS NOT NULL
    """
    
    result = client.query(query).result()
    stock = {}
    for row in result:
        name = row.name.strip() if row.name else ""
        if not name:
            continue
        stock[name] = {
            "id": row.id,
            "name": name,
            "code": row.code or "",
            "article": row.article or "",
            "type": row.type,
            "stock": float(row.stock or 0),
            "reserve": float(row.reserve or 0),
            "in_transit": float(row.in_transit or 0),
            "size": row.size or "",
            "color": row.color or "",
            "sale_price": float(row.sale_price or 0),
            "buy_price": float(row.buy_price or 0)
        }
    
    print(f"    Found {len(stock)} items")
    return stock


def extract_model(name):
    """Extract base model without size/color"""
    model = re.sub(r'\s*\d{3,4}x?\d*\s*', ' ', name)
    model = re.sub(r'\s*\([^)]*\)\s*', ' ', model)
    return re.sub(r'\s+', ' ', model).strip()


def calculate_abc(items):
    sorted_items = sorted(items, key=lambda x: x.get("revenue_90d", 0), reverse=True)
    total = sum(i.get("revenue_90d", 0) for i in sorted_items)
    if total == 0:
        return {i["name"]: "C" for i in sorted_items}
    
    abc = {}
    cum = 0
    for item in sorted_items:
        cum += item.get("revenue_90d", 0)
        pct = cum / total
        abc[item["name"]] = "A" if pct <= 0.7 else ("B" if pct <= 0.9 else "C")
    return abc


def get_months():
    """Generate planning months"""
    today = datetime.now()
    months = []
    for i in range(3):
        dt = today + timedelta(days=30 * i)
        m = dt.replace(day=1)
        _, days = calendar.monthrange(m.year, m.month)
        name_ru = ["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                   "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"][m.month]
        months.append({
            "id": m.strftime("%Y-%m"),
            "name_ru": f"{name_ru} {m.year}",
            "days": days
        })
    return months


def create_justification(item, target_days):
    """Create justification text"""
    free = item["stock_free"]
    daily = item["daily_sales"]
    incoming = item["incoming"]
    to_produce = item["to_produce"]
    
    if to_produce <= 0:
        return f"✅ Запас достаточен ({free:.0f} шт)"
    
    parts = []
    if free < 0:
        parts.append(f"⚠️ Дефицит {abs(free):.0f} шт")
    elif free == 0:
        parts.append("⚠️ Нет остатка")
    else:
        parts.append(f"Остаток: {free:.0f}")
    
    parts.append(f"Продажи: {daily:.1f}/день")
    if incoming > 0:
        parts.append(f"Ожидание: +{incoming:.0f}")
    parts.append(f"Цель: {target_days}д = {daily * target_days:.0f}")
    parts.append(f"→ Произвести: {to_produce:.0f}")
    
    return " | ".join(parts)


def main():
    print("=" * 60)
    print("PRODUCTION PLAN CALCULATOR v2.1")
    print("=" * 60)
    
    client = get_bq_client()
    
    sales = fetch_sales_with_groups(client)
    stock = fetch_stock(client)
    months = get_months()
    
    print(f"\nMonths: {[m['name_ru'] for m in months]}")
    print(f"Matching sales to stock...")
    
    # Match by name
    matched = 0
    plan_items = []
    
    for name, sales_data in sales.items():
        if name not in stock:
            continue
        
        matched += 1
        stock_data = stock[name]
        
        qty_90d = sales_data["qty_90d"]
        revenue_90d = sales_data["revenue_90d"]
        daily_sales = qty_90d / SALES_LOOKBACK_DAYS
        free_stock = stock_data["stock"] - stock_data["reserve"]
        incoming = stock_data["in_transit"]
        available = free_stock + incoming
        coverage = available / daily_sales if daily_sales > 0 else 999
        
        # Calculate per month
        monthly = {}
        for m in months:
            target = daily_sales * m["days"]
            need = max(0, target - available)
            monthly[m["id"]] = {
                "days": m["days"],
                "target": round(target, 0),
                "to_produce": round(need, 0)
            }
        
        # Default 30 days
        target_30 = daily_sales * 30
        to_produce = max(0, target_30 - available)
        
        item = {
            "name": name,
            "id": stock_data["id"],
            "model": extract_model(name),
            "code": stock_data["code"],
            "size": stock_data["size"],
            "color": stock_data["color"],
            "group1": sales_data["group1"],
            "group2": sales_data["group2"],
            "group3": sales_data["group3"],
            "group4": sales_data["group4"],
            "sales_90d": round(qty_90d, 1),
            "revenue_90d": round(revenue_90d, 0),
            "daily_sales": round(daily_sales, 2),
            "stock_total": round(stock_data["stock"], 0),
            "stock_reserve": round(stock_data["reserve"], 0),
            "stock_free": round(free_stock, 0),
            "incoming": round(incoming, 0),
            "available": round(available, 0),
            "coverage_days": min(999, round(coverage, 0)),
            "to_produce": round(to_produce, 0),
            "monthly": monthly
        }
        item["justification"] = create_justification(item, 30)
        plan_items.append(item)
    
    print(f"  Matched: {matched} items")
    
    # ABC
    abc = calculate_abc(plan_items)
    for item in plan_items:
        item["abc"] = abc.get(item["name"], "C")
    
    # Sort by urgency
    plan_items.sort(key=lambda x: (x["coverage_days"], -x["revenue_90d"]))
    
    # Summary
    need_prod = len([i for i in plan_items if i["to_produce"] > 0])
    total_prod = sum(i["to_produce"] for i in plan_items)
    abc_cnt = {"A": 0, "B": 0, "C": 0}
    for i in plan_items:
        abc_cnt[i["abc"]] += 1
    
    output = {
        "generated_at": datetime.now().isoformat(),
        "months": months,
        "summary": {
            "totals": {
                "items_analyzed": len(plan_items),
                "items_need_production": need_prod,
                "total_to_produce": round(total_prod, 0)
            },
            "abc_distribution": abc_cnt
        },
        "items": plan_items
    }
    
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ Saved: {OUTPUT_FILE}")
    print(f"  Items: {len(plan_items)}, Need: {need_prod}, Total: {total_prod:,.0f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
