"""
Fetch Lost Profit Analysis from BigQuery
Calculates potential revenue lost based on sales gap analysis.
Includes detailed evidence of stockout periods.
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/dashboard/data")

# Stock threshold (typical dealer order is 5-6 pcs)
MIN_STOCK_THRESHOLD = 6
PROFIT_MARGIN = 0.30  # 30% estimated margin
# Days without sales to consider as stock-out for high-velocity products
STOCKOUT_GAP_DAYS = 7


def get_client():
    """Create authenticated BigQuery client"""
    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=["https://www.googleapis.com/auth/bigquery"]
    )
    return bigquery.Client(project=PROJECT_ID, credentials=credentials)


def save_json(filename, data):
    """Save data to JSON file"""
    with open(OUTPUT_DIR / filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    print(f"  Saved: {filename}")


def fetch_daily_sales_by_model(client):
    """Fetch daily sales per model from rpt_prodazhi + brv_demand_positions (for recent data)"""
    print("  Fetching daily sales by model...")
    
    # Use rpt_prodazhi for historical data, supplement with brv_demand_positions for recent
    query = f"""
    -- Historical sales from CloudReports (until Nov 2025)
    SELECT
        data_documenta as sale_date,
        naimenovanie_tovara_bez_modif as model_name,
        gruppa1,
        gruppa2,
        gruppa3,
        gruppa4,
        SUM(kolichestvo) as qty_sold,
        SUM(summa) as revenue,
        COUNT(*) as transactions
    FROM `{PROJECT_ID}.{DATASET_ID}.rpt_prodazhi`
    WHERE data_documenta >= '2022-01-01'
        AND gruppa1 = '5 Готовая продукция'
        AND kolichestvo > 0
        AND naimenovanie_tovara_bez_modif IS NOT NULL
    GROUP BY sale_date, model_name, gruppa1, gruppa2, gruppa3, gruppa4
    
    UNION ALL
    
    -- Recent sales from synced brv_demand_positions (December 2025+)
    SELECT
        DATE(dp.event_moment) as sale_date,
        -- Use variant/product name, extract model (before parenthesis with color/size)
        REGEXP_REPLACE(COALESCE(v.name, p.name, 'Неизвестный товар'), r'\s*\(.*$', '') as model_name,
        '5 Готовая продукция' as gruppa1,
        '' as gruppa2,
        '' as gruppa3,
        '' as gruppa4,
        SUM(SAFE_CAST(dp.quantity AS FLOAT64)) as qty_sold,
        SUM(SAFE_CAST(dp.quantity AS FLOAT64) * SAFE_CAST(dp.price AS FLOAT64) / 100) as revenue,
        COUNT(*) as transactions
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` dp
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_variant` v 
        ON dp.assortment LIKE CONCAT('%/variant/', v.id)
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_product` p 
        ON dp.assortment LIKE CONCAT('%/product/', p.id)
           OR v.product LIKE CONCAT('%/', p.id)
    WHERE DATE(dp.event_moment) > '2025-11-28'  -- After rpt_prodazhi cutoff
        AND SAFE_CAST(dp.quantity AS FLOAT64) > 0
    GROUP BY sale_date, model_name, gruppa1, gruppa2, gruppa3, gruppa4
    
    ORDER BY model_name, sale_date
    """
    
    rows = list(client.query(query).result())
    print(f"    Found {len(rows)} daily model sales records")
    return rows


def analyze_sales_gaps(sales_data):
    """Analyze gaps in sales patterns to detect stock-outs with detailed evidence"""
    print("  Analyzing sales gaps...")
    
    # Group sales by model
    models = defaultdict(list)
    for row in sales_data:
        if row.sale_date and row.model_name:
            models[row.model_name].append({
                'date': row.sale_date,
                'qty': float(row.qty_sold) if row.qty_sold else 0,
                'revenue': float(row.revenue) if row.revenue else 0,
                'gruppa2': row.gruppa2 or '',
                'gruppa3': row.gruppa3 or '',
                'gruppa4': row.gruppa4 or ''
            })
    
    print(f"    Found {len(models)} unique models")
    
    lost_profit_by_model = {}
    lost_profit_by_date = defaultdict(lambda: {
        'date': None,
        'total_lost_revenue': 0,
        'total_lost_profit': 0,
        'affected_models': 0,
        'details': []
    })
    
    # NEW: Collect stockout periods for evidence
    stockout_periods = []
    
    for model_name, sales in models.items():
        if len(sales) < 5:  # Need enough data points
            continue
        
        # Sort by date
        sales.sort(key=lambda x: x['date'])
        
        # ===== OUTLIER DETECTION =====
        # Calculate median quantity to detect spike orders
        quantities = sorted([s['qty'] for s in sales])
        median_qty = quantities[len(quantities) // 2]
        
        # If median is 0, use average as fallback
        if median_qty == 0:
            median_qty = sum(quantities) / len(quantities) if quantities else 1
        
        # Filter out outlier sales (>5x median = likely a bulk order, not regular sales)
        OUTLIER_THRESHOLD = 5.0
        normal_sales = [s for s in sales if s['qty'] <= median_qty * OUTLIER_THRESHOLD]
        
        # If too few normal sales remain, skip this model (likely mostly bulk orders)
        if len(normal_sales) < 5:
            continue
        
        # Calculate average daily velocity from NORMAL sales only (excluding spikes)
        total_qty = sum(s['qty'] for s in normal_sales)
        total_revenue = sum(s['revenue'] for s in normal_sales)
        
        date_range = (sales[-1]['date'] - sales[0]['date']).days + 1
        if date_range <= 0:
            continue
        
        # Calculate days with normal sales
        sales_days = len(normal_sales)
        avg_qty_per_sale_day = total_qty / sales_days if sales_days > 0 else 0
        avg_revenue_per_sale_day = total_revenue / sales_days if sales_days > 0 else 0
        
        # For high velocity products (more than 1 sale per week on average)
        sales_frequency = sales_days / (date_range / 7)  # sales per week
        
        if sales_frequency < 0.5:  # Less than biweekly sales - not high velocity
            continue
        
        # Find gaps in sales
        gruppa2 = sales[0]['gruppa2'] if sales else ''
        gruppa3 = sales[0]['gruppa3'] if sales else ''
        gruppa4 = sales[0]['gruppa4'] if sales else ''

        model_lost_revenue = 0
        model_lost_profit = 0
        model_days_without_stock = 0
        model_lost_units = 0
        model_stockout_periods = []
        
        for i in range(1, len(sales)):
            prev_date = sales[i-1]['date']
            curr_date = sales[i]['date']
            gap_days = (curr_date - prev_date).days - 1
            
            # If gap is larger than expected based on sales frequency
            expected_gap = 7 / sales_frequency if sales_frequency > 0 else 14
            
            if gap_days > max(STOCKOUT_GAP_DAYS, expected_gap * 1.5):
                # This is likely a stock-out period
                estimated_lost_days = gap_days - int(expected_gap)
                if estimated_lost_days > 0:
                    lost_qty = avg_qty_per_sale_day * (estimated_lost_days / expected_gap) * (expected_gap / 7)
                    lost_revenue = avg_revenue_per_sale_day * (estimated_lost_days / expected_gap) * (expected_gap / 7)
                    lost_profit = lost_revenue * PROFIT_MARGIN
                    
                    model_lost_revenue += lost_revenue
                    model_lost_profit += lost_profit
                    model_days_without_stock += estimated_lost_days
                    model_lost_units += lost_qty
                    
                    # Record stockout period with evidence
                    stockout_start = prev_date + timedelta(days=1)
                    stockout_end = curr_date - timedelta(days=1)
                    
                    period_info = {
                        'model': model_name[:60],
                        'category': gruppa2,
                        'gruppa2': gruppa2,
                        'gruppa3': gruppa3,
                        'gruppa4': gruppa4,

                        'stockout_start': stockout_start.isoformat(),
                        'stockout_end': stockout_end.isoformat(),
                        'last_sale_before': prev_date.isoformat(),
                        'first_sale_after': curr_date.isoformat(),
                        'gap_days': gap_days,
                        'estimated_lost_days': int(estimated_lost_days),
                        'lost_revenue': round(lost_revenue, 2),
                        'lost_profit': round(lost_profit, 2),
                        'lost_units': round(lost_qty, 1),
                        'avg_weekly_sales': round(avg_qty_per_sale_day * 7 / expected_gap, 1)
                    }
                    
                    model_stockout_periods.append(period_info)
                    stockout_periods.append(period_info)
                    
                    # Distribute loss across gap days for daily rollup
                    loss_per_day = lost_profit / estimated_lost_days if estimated_lost_days > 0 else 0
                    revenue_per_day = lost_revenue / estimated_lost_days if estimated_lost_days > 0 else 0
                    
                    for d in range(1, int(estimated_lost_days) + 1):
                        gap_date = prev_date + timedelta(days=d)
                        date_str = gap_date.isoformat()
                        
                        lost_profit_by_date[date_str]['date'] = date_str
                        lost_profit_by_date[date_str]['total_lost_revenue'] += revenue_per_day
                        lost_profit_by_date[date_str]['total_lost_profit'] += loss_per_day
                        
                        # Add to details (but limit size)
                        if len(lost_profit_by_date[date_str]['details']) < 20:
                            lost_profit_by_date[date_str]['details'].append({
                                'model': model_name[:40],
                                'lost_profit': round(loss_per_day, 2),
                                'lost_revenue': round(revenue_per_day, 2)
                            })
        
        if model_lost_profit > 0:
            lost_profit_by_model[model_name] = {
                'model': model_name[:60],
                'category': f"5 Готовая продукция/{gruppa2}",
                'total_lost_revenue': round(model_lost_revenue, 2),
                'total_lost_profit': round(model_lost_profit, 2),
                'days_understocked': int(model_days_without_stock),
                'total_lost_units': round(model_lost_units, 1),
                'sales_frequency': round(sales_frequency, 2),
                'stockout_count': len(model_stockout_periods),
                'stockout_periods': model_stockout_periods[-5:]  # Last 5 periods
            }
    
    # Count affected models per date
    for date_str, data in lost_profit_by_date.items():
        data['affected_models'] = len(data['details'])
    
    # Sort stockout periods by date (most recent first)
    stockout_periods.sort(key=lambda x: x['stockout_start'], reverse=True)
    
    return lost_profit_by_model, dict(lost_profit_by_date), stockout_periods


def aggregate_monthly(daily_data):
    """Aggregate daily lost profit into monthly summaries"""
    monthly = defaultdict(lambda: {
        "month": "",
        "total_lost_revenue": 0,
        "total_lost_profit": 0,
        "days_with_loss": 0,
        "total_affected_models": 0
    })
    
    for date_str, data in daily_data.items():
        month_key = date_str[:7]  # YYYY-MM
        monthly[month_key]["month"] = month_key
        monthly[month_key]["total_lost_revenue"] += data["total_lost_revenue"]
        monthly[month_key]["total_lost_profit"] += data["total_lost_profit"]
        monthly[month_key]["days_with_loss"] += 1
        monthly[month_key]["total_affected_models"] += data["affected_models"]
    
    result = sorted(monthly.values(), key=lambda x: x["month"], reverse=True)
    return result


def main():
    print("Fetching Lost Profit Analysis from BigQuery...")
    print(f"Project: {PROJECT_ID}")
    print(f"Dataset: {DATASET_ID}")
    print(f"Method: Sales gap analysis with evidence")
    print()
    
    client = get_client()
    
    # Fetch sales data
    print("1. Fetching sales data...")
    sales_data = fetch_daily_sales_by_model(client)
    
    # Analyze gaps
    print("\n2. Analyzing sales gaps for stock-outs...")
    model_data, daily_data, stockout_periods = analyze_sales_gaps(sales_data)
    
    # Aggregate monthly
    print("\n3. Aggregating monthly data...")
    monthly_data = aggregate_monthly(daily_data)
    
    # Calculate summary
    total_lost_revenue = sum(m["total_lost_revenue"] for m in model_data.values())
    total_lost_profit = sum(m["total_lost_profit"] for m in model_data.values())
    
    # Sort and prepare outputs
    daily_list = sorted(
        [{'date': k, **v} for k, v in daily_data.items()],
        key=lambda x: x['date'],
        reverse=True
    )
    
    # Limit details per day
    for d in daily_list:
        d['details'] = sorted(d.get('details', []), key=lambda x: x.get('lost_profit', 0), reverse=True)[:10]
    
    model_list = sorted(model_data.values(), key=lambda x: x["total_lost_profit"], reverse=True)
    
    # Find worst day
    worst_day = max(daily_data.values(), key=lambda x: x["total_lost_profit"]) if daily_data else None
    
    summary = {
        "total_lost_revenue": round(total_lost_revenue, 2),
        "total_lost_profit": round(total_lost_profit, 2),
        "total_days_analyzed": len(daily_data),
        "total_models_affected": len(model_data),
        "total_stockout_periods": len(stockout_periods),
        "worst_day": worst_day["date"] if worst_day else None,
        "worst_day_loss": round(worst_day["total_lost_profit"], 2) if worst_day else 0,
        "stock_threshold": MIN_STOCK_THRESHOLD,
        "profit_margin": PROFIT_MARGIN,
        "method": "sales_gap_analysis"
    }
    
    # Build output
    output = {
        "last_updated": datetime.now().isoformat(),
        "summary": summary,
        "monthly": monthly_data[:24],
        "daily": daily_list[:365],
        "by_model": model_list[:100],
        "stockout_periods": stockout_periods[:200]  # Top 200 stockout periods
    }
    
    save_json("lost_profit_analysis.json", output)
    
    print(f"\n4. Summary:")
    print(f"   Total lost revenue: {total_lost_revenue:,.0f}")
    print(f"   Total lost profit: {total_lost_profit:,.0f}")
    print(f"   Days with losses: {len(daily_data)}")
    print(f"   Models affected: {len(model_data)}")
    print(f"   Stockout periods found: {len(stockout_periods)}")
    if worst_day:
        print(f"   Worst day: {worst_day['date']} ({worst_day['total_lost_profit']:,.0f} lost)")
    
    print("\nDone! Data saved to:", OUTPUT_DIR / "lost_profit_analysis.json")


if __name__ == "__main__":
    main()
