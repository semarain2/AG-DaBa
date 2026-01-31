"""
Fetch dashboard data from BigQuery
Project: moysklad-cloudreports
Dataset: MoiSklad
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
from pathlib import Path
from datetime import datetime
import os

# Configuration
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-cloudreports-8efe83c5bf94.json")
OUTPUT_DIR = Path("e:/AG/Big Query Da analytic/dashboard/data")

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


def fetch_organizations(client):
    """Fetch organizations list"""
    query = f"""
    SELECT DISTINCT 
        id,
        name
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_organization`
    WHERE name IS NOT NULL
    ORDER BY name
    """
    rows = list(client.query(query).result())
    orgs = [{"id": r.id, "name": r.name} for r in rows]
    
    save_json("organizations.json", {
        "last_updated": datetime.now().isoformat(),
        "organizations": orgs
    })
    return orgs


def fetch_product_groups(client):
    """Fetch product category hierarchy"""
    query = f"""
    SELECT DISTINCT
        id,
        name,
        pathName
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_productfolder`
    WHERE name IS NOT NULL
    ORDER BY pathName, name
    """
    rows = list(client.query(query).result())
    
    # Build hierarchy
    group1_set = set()
    group2_by_group1 = {}
    
    for r in rows:
        path = r.pathName or ""
        name = r.name or ""
        
        # Parse path to get hierarchy levels
        parts = path.split("/") if path else []
        
        if len(parts) >= 1:
            g1 = parts[0]
            group1_set.add(g1)
            
            if len(parts) >= 2:
                g2 = parts[1]
                if g1 not in group2_by_group1:
                    group2_by_group1[g1] = set()
                group2_by_group1[g1].add(g2)
    
    # Convert sets to sorted lists
    group1 = sorted(list(group1_set))
    group2_by_group1 = {k: sorted(list(v)) for k, v in group2_by_group1.items()}
    
    save_json("product_groups.json", {
        "last_updated": datetime.now().isoformat(),
        "group1": group1,
        "group2_by_group1": group2_by_group1
    })
    return group1, group2_by_group1


def fetch_main_metrics(client, orgs):
    """Fetch daily sales metrics from brv_demand - 2024 only"""
    # moment format is 'YYYY-MM-DD HH:MM:SS.mmm'
    # organization format is 'entity/organization/ID'
    query = f"""
    WITH all_sales AS (
        -- Отгрузки (положительная выручка)
        SELECT
            SAFE_CAST(d.moment AS TIMESTAMP) as moment,
            d.organization,
            d.agent,
            SAFE_CAST(d.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(d.rate, '$.value') AS FLOAT64), 1.0) as amount,
            1 as doc_type  -- demand
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand` d
        WHERE CAST(d.applicable AS STRING) = 'true'
            AND d.moment IS NOT NULL
        
        UNION ALL
        
        -- Возвраты (отрицательная выручка)
        SELECT
            SAFE_CAST(r.moment AS TIMESTAMP) as moment,
            r.organization,
            r.agent,
            -1 * SAFE_CAST(r.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(r.rate, '$.value') AS FLOAT64), 1.0) as amount,
            -1 as doc_type  -- return
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_salesreturn` r
        WHERE CAST(r.applicable AS STRING) = 'true'
            AND r.moment IS NOT NULL
    )
    SELECT
        DATE(moment) as sale_date,
        o.name as organization,
        SUM(CASE WHEN doc_type = 1 THEN 1 ELSE 0 END) as orders_count,
        SUM(amount) as revenue,
        COUNT(DISTINCT agent) as unique_customers
    FROM all_sales s
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_organization` o 
        ON REGEXP_EXTRACT(s.organization, r'organization/([^/]+)') = o.id
    WHERE moment >= '2024-01-01'
    GROUP BY sale_date, organization
    ORDER BY sale_date DESC
    """
    
    rows = list(client.query(query).result())
    
    # СЕБЕСТОИМОСТЬ - из brv_monthly_pnl (синхронизировано из МойСклад отчёта прибыльности)
    cost_query = f"""
    SELECT month, cost_of_goods_sold
    FROM `{PROJECT_ID}.{DATASET_ID}.brv_monthly_pnl`
    """
    
    cost_rows = list(client.query(cost_query).result())
    cost_by_month = {}
    for c in cost_rows:
        cost_by_month[c.month] = float(c.cost_of_goods_sold) if c.cost_of_goods_sold else 0
    
    # ОПЕРАЦИОННЫЕ РАСХОДЫ И НАЛОГИ - из paymentout + cashout
    expenses_query = f"""
    WITH all_expenses AS (
        -- Банковские платежи (paymentout)
        SELECT moment, organization, 
            REGEXP_EXTRACT(expenseItem, r'expenseitem/([^/]+)') as expense_id,
            sum, rate
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_paymentout`
        WHERE CAST(applicable AS STRING) = 'true'
            AND moment IS NOT NULL AND SAFE_CAST(moment AS TIMESTAMP) >= '2024-01-01'
        UNION ALL
        -- Расходные ордера (cashout)
        SELECT moment, organization, 
            REGEXP_EXTRACT(expenseItem, r'expenseitem/([a-f0-9-]+)') as expense_id,
            sum, rate
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_cashout`
        WHERE CAST(applicable AS STRING) = 'true'
            AND moment IS NOT NULL AND SAFE_CAST(moment AS TIMESTAMP) >= '2024-01-01'
    )
    SELECT
        FORMAT_TIMESTAMP('%Y-%m', SAFE_CAST(p.moment AS TIMESTAMP)) as month,
        o.name as organization,
        -- Налоги и сборы
        SUM(CASE WHEN e.name = 'Налоги и сборы' 
            THEN SAFE_CAST(p.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(p.rate, '$.value') AS FLOAT64), 1.0) 
            ELSE 0 END) / 100 as taxes,
        -- Операционные расходы = все кроме Перемещение, Закупка товаров, Налоги, Возврат
        SUM(CASE WHEN COALESCE(e.name, '') NOT IN ('Перемещение', 'Закупка товаров', 'Налоги и сборы', 'Возврат', '') 
            THEN SAFE_CAST(p.sum AS FLOAT64) * COALESCE(SAFE_CAST(JSON_VALUE(p.rate, '$.value') AS FLOAT64), 1.0) 
            ELSE 0 END) / 100 as operating_expenses
    FROM all_expenses p
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_organization` o 
        ON REGEXP_EXTRACT(p.organization, r'organization/([^/]+)') = o.id
    LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_expenseitem` e ON p.expense_id = e.id
    GROUP BY month, organization
    """
    
    expenses_rows = list(client.query(expenses_query).result())
    expenses_by_month = {}
    for e in expenses_rows:
        month = e.month
        org = e.organization or "Неизвестно"
        key = (month, org)
        # Только налоги и опер расходы - себестоимость в cost_by_month
        expenses_by_month[key] = {
            "taxes": float(e.taxes) if e.taxes else 0,
            "operating_expenses": float(e.operating_expenses) if e.operating_expenses else 0
        }
    
    daily = []
    total_revenue = 0
    total_orders = 0
    total_expenses = 0
    
    for r in rows:
        if r.sale_date:
            revenue = (float(r.revenue) / 100) if r.revenue else 0  # Convert kopecks to rubles
            orders = int(r.orders_count) if r.orders_count else 0
            month_key = r.sale_date.strftime('%Y-%m')
            org = r.organization or "Неизвестно"
            
            daily.append({
                "date": r.sale_date.isoformat() if r.sale_date else None,
                "organization": org,
                "orders_count": orders,
                "revenue": revenue,
                "unique_customers": int(r.unique_customers) if r.unique_customers else 0
            })
            
            total_revenue += revenue
            total_orders += orders
    
    # Calculate total expenses (sum all categories)
    total_cost_of_goods = sum(cost_by_month.values())  # Из brv_monthly_pnl
    total_operating = 0
    total_taxes = 0
    for exp in expenses_by_month.values():
        total_operating += exp.get("operating_expenses", 0)
        total_taxes += exp.get("taxes", 0)
    total_expenses = total_cost_of_goods + total_operating + total_taxes
    
    # Calculate summary with profit
    net_profit = total_revenue - total_expenses
    summary = {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "avg_check": total_revenue / total_orders if total_orders > 0 else 0,
        "total_cost_of_goods": total_cost_of_goods,
        "total_operating_expenses": total_operating,
        "total_taxes": total_taxes,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
        "profit_margin": (net_profit / total_revenue * 100) if total_revenue > 0 else 0
    }
    
    save_json("main_metrics.json", {
        "last_updated": datetime.now().isoformat(),
        "summary": summary,
        "daily": daily,
        "expenses_by_month": {f"{k[0]}|{k[1]}": v for k, v in expenses_by_month.items()},
        "cost_by_month": cost_by_month  # Себестоимость отдельно по месяцам (не по организациям)
    })
    return summary, daily


def fetch_products_analysis(client):
    """Fetch product sales from brv_customerorder_positions - 5 Готовая продукция"""
    # Use customerorder_positions which has 5 Готовая продукция data
    query = f"""
    WITH product_sales AS (
        SELECT
            p.id as product_id,
            p.name as product_name,
            p.pathName as category,
            REGEXP_EXTRACT(p.name, r'^([^0-9]*[0-9]+)') as base_name,
            SAFE_CAST(cop.quantity AS FLOAT64) * SAFE_CAST(cop.price AS FLOAT64) as line_revenue,
            SAFE_CAST(cop.quantity AS FLOAT64) as qty,
            cop.entity_id as order_id,
            co.moment as order_moment,
            co.agent as customer
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_customerorder_positions` cop
        JOIN `{PROJECT_ID}.{DATASET_ID}.brv_customerorder` co ON cop.entity_id = co.id
        LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_product` p 
            ON REGEXP_EXTRACT(cop.assortment, r'product/([^/]+)') = p.id
        WHERE CAST(co.applicable AS STRING) = 'true'
            AND p.pathName LIKE '5 Готовая продукция%'
    ),
    grouped_products AS (
        SELECT
            COALESCE(base_name, product_name) as product_name,
            SPLIT(category, '/')[SAFE_OFFSET(0)] as group1,
            SPLIT(category, '/')[SAFE_OFFSET(1)] as group2,
            SPLIT(category, '/')[SAFE_OFFSET(2)] as group3,
            category,
            SUM(line_revenue) as revenue,
            SUM(qty) as quantity,
            COUNT(DISTINCT order_id) as transactions,
            COUNT(DISTINCT customer) as unique_customers,
            MAX(order_moment) as last_sale
        FROM product_sales
        GROUP BY product_name, category, group1, group2, group3
    )
    SELECT *
    FROM grouped_products
    WHERE product_name IS NOT NULL AND revenue > 0
    ORDER BY revenue DESC
    LIMIT 500
    """
    
    rows = list(client.query(query).result())
    
    products = []
    total_revenue = 0
    
    for r in rows:
        revenue = (float(r.revenue) / 100) if r.revenue else 0  # Convert kopecks to rubles
        total_revenue += revenue
        
        # Parse category path
        category = r.category or ""
        parts = category.split("/") if category else []
        
        products.append({
            "name": r.product_name or "Неизвестный товар",
            "category": category,
            "group1": parts[0] if len(parts) > 0 else "",
            "group2": parts[1] if len(parts) > 1 else "",
            "group3": parts[2] if len(parts) > 2 else "",
            "revenue": revenue,
            "profit": revenue * 0.3,  # Estimated 30% margin
            "quantity": float(r.quantity) if r.quantity else 0,
            "transactions": int(r.transactions) if r.transactions else 0,
            "last_sale": r.last_sale
        })
    
    # Calculate percentages and ABC
    for p in products:
        p["revenue_pct"] = (p["revenue"] / total_revenue * 100) if total_revenue > 0 else 0
        p["profit_pct"] = p["revenue_pct"]  # Same as margin is constant
        
        # ABC classification
        if p["revenue_pct"] > 5:
            p["abc_revenue"] = "A"
            p["abc_profit"] = "A"
        elif p["revenue_pct"] > 1:
            p["abc_revenue"] = "B"
            p["abc_profit"] = "B"
        else:
            p["abc_revenue"] = "C"
            p["abc_profit"] = "C"
    
    save_json("products_analysis.json", {
        "last_updated": datetime.now().isoformat(),
        "total_revenue": total_revenue,
        "total_profit": total_revenue * 0.3,
        "products": products
    })
    return products


def fetch_counterparties_analysis(client):
    """Fetch counterparty (customer) analysis - 2024 only"""
    # agent format is 'entity/counterparty/ID'
    query = f"""
    WITH customer_sales AS (
        SELECT
            c.id as customer_id,
            c.name as customer_name,
            SUM(SAFE_CAST(d.sum AS FLOAT64)) as revenue,
            COUNT(*) as orders_count,
            AVG(SAFE_CAST(d.sum AS FLOAT64)) as avg_check,
            MAX(d.moment) as last_order
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand` d
        LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_counterparty` c 
            ON REGEXP_EXTRACT(d.agent, r'counterparty/([^/]+)') = c.id
        WHERE CAST(d.applicable AS STRING) = 'true'
            AND d.moment >= '2024-01-01'
        GROUP BY customer_id, customer_name
    )
    SELECT *
    FROM customer_sales
    WHERE customer_name IS NOT NULL AND revenue > 0
    ORDER BY revenue DESC
    LIMIT 200
    """
    
    rows = list(client.query(query).result())
    
    counterparties = []
    total_revenue = 0
    
    for r in rows:
        revenue = (float(r.revenue) / 100) if r.revenue else 0  # Convert kopecks to rubles
        total_revenue += revenue
        
        counterparties.append({
            "id": r.customer_id,
            "name": r.customer_name or "Неизвестный контрагент",
            "revenue": revenue,
            "orders_count": int(r.orders_count) if r.orders_count else 0,
            "avg_check": (float(r.avg_check) / 100) if r.avg_check else 0,  # Convert kopecks to rubles
            "last_order": r.last_order
        })
    
    # Calculate percentages and ABC
    cumulative_pct = 0
    for cp in counterparties:
        cp["revenue_pct"] = (cp["revenue"] / total_revenue * 100) if total_revenue > 0 else 0
        cumulative_pct += cp["revenue_pct"]
        
        if cumulative_pct <= 80:
            cp["abc"] = "A"
        elif cumulative_pct <= 95:
            cp["abc"] = "B"
        else:
            cp["abc"] = "C"
        
        # Calculate days since last order
        if cp["last_order"]:
            try:
                last = datetime.fromisoformat(cp["last_order"].replace("Z", "+00:00"))
                cp["days_since_last"] = (datetime.now(last.tzinfo) - last).days
            except:
                cp["days_since_last"] = None
        else:
            cp["days_since_last"] = None
    
    save_json("counterparties_analysis.json", {
        "last_updated": datetime.now().isoformat(),
        "total_revenue": total_revenue,
        "counterparties": counterparties
    })
    return counterparties


def main():
    print("Fetching dashboard data from BigQuery...")
    print(f"Project: {PROJECT_ID}")
    print(f"Dataset: {DATASET_ID}")
    print(f"Output: {OUTPUT_DIR}")
    print()
    
    client = get_client()
    
    print("1. Fetching organizations...")
    orgs = fetch_organizations(client)
    print(f"   Found {len(orgs)} organizations")
    
    print("2. Fetching product groups...")
    group1, group2_by_group1 = fetch_product_groups(client)
    print(f"   Found {len(group1)} top-level groups")
    
    print("3. Fetching main metrics (daily sales)...")
    summary, daily = fetch_main_metrics(client, orgs)
    print(f"   Found {len(daily)} daily records")
    print(f"   Total revenue: {summary['total_revenue']:,.0f}")
    
    print("4. Fetching products analysis...")
    products = fetch_products_analysis(client)
    print(f"   Found {len(products)} products with sales")
    
    print("5. Fetching counterparties analysis...")
    counterparties = fetch_counterparties_analysis(client)
    print(f"   Found {len(counterparties)} counterparties")
    
    print()
    print("Done! All data saved to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
