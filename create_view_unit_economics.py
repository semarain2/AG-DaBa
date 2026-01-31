from google.cloud import bigquery
from google.oauth2 import service_account
from pathlib import Path
import os

# --- CONFIG ---
PROJECT_ID = "moysklad-cloudreports"
DATASET_ID = "MoiSklad_Sync"
CREDENTIALS_FILE = Path("e:/AG/Big Query Da analytic/moysklad-sync-key.json")

def create_view():
    print(f"🔌 Connecting to BigQuery: {PROJECT_ID}.{DATASET_ID}...")
    creds = service_account.Credentials.from_service_account_file(str(CREDENTIALS_FILE))
    client = bigquery.Client(project=PROJECT_ID, credentials=creds)

    view_id = f"{PROJECT_ID}.{DATASET_ID}.view_unit_economics"
    
    # SQL FOR UNIT ECONOMICS
    # Joins Demand (Sales) -> Positions -> Assortment (Cost)
    # Calculates Revenue, COGS, Margin per transaction.
    
    sql = f"""
    CREATE OR REPLACE VIEW `{view_id}` AS
    WITH sales AS (
        SELECT 
            d.moment as sale_date,
            d.name as doc_number,
            d.description as order_comment,
            
            -- Extract IDs from URL strings
            -- Example: https://.../entity/counterparty/UUID
            REGEXP_EXTRACT(d.agent, r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$') as agent_id,
            REGEXP_EXTRACT(d.organization, r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$') as org_id,
            REGEXP_EXTRACT(d.store, r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$') as store_id,
            
            -- Item details from joined positions table
            -- Product Assortment (also likely a URL string in the positions table, check just in case, or just take raw for now)
            TRIM(REGEXP_EXTRACT(dp.assortment, r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$')) as product_id,
            CAST(dp.quantity AS FLOAT64) as quantity,
            CAST(dp.price AS FLOAT64) / 100 as price,  -- Prices in MS are in kopecks
            (CAST(dp.quantity AS FLOAT64) * CAST(dp.price AS FLOAT64)) / 100 as revenue,
            CAST(dp.discount AS FLOAT64) / 100 as discount_amount
            
        -- JOIN Demand (Parent) with DemandPositions (Child)
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand` d
        LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` dp
            ON d.id = dp.entity_id
    ),
    
    costs AS (
        SELECT 
            id as product_id,
            name as product_name,
            code as product_code,
            -- Note: This is CURRENT buy price, not historical. 
            -- Assuming buyPrice is a JSON string, extract value and cast. 
            -- If it's a struct, this might fail, but given previous errors, it's likely a string.
            -- Safest approach: Create a temporary function or just try JSON_EXTRACT_SCALAR
            CAST(JSON_EXTRACT_SCALAR(buyPrice, '$.value') AS FLOAT64) / 100 as unit_cost
        FROM `{PROJECT_ID}.{DATASET_ID}.brv_assortment`
    )

    SELECT 
        s.sale_date,
        FORMAT_TIMESTAMP('%Y-%m', s.sale_date) as month,
        s.doc_number,
        c.product_name,
        c.product_code,
        s.quantity,
        s.price,
        s.revenue,
        IFNULL(c.unit_cost, 0) as unit_cost,
        
        -- COGS = Qty * UnitCost
        (s.quantity * IFNULL(c.unit_cost, 0)) as cogs,
        
        -- Margin = Revenue - COGS
        s.revenue - (s.quantity * IFNULL(c.unit_cost, 0)) as margin,
        
        -- Margin %
        SAFE_DIVIDE(
            (s.revenue - (s.quantity * IFNULL(c.unit_cost, 0))), 
            NULLIF(s.revenue, 0)
        ) as margin_percent

    FROM sales s
    LEFT JOIN costs c ON s.product_id = c.product_id
    """

    print("🛠️ Creating View...")
    try:
        job = client.query(sql)
        job.result()
        print(f"✅ View created successfully: {view_id}")
        print("\nPossible next steps:")
        print("1. Go to Looker Studio")
        print("2. Add Data Source -> BigQuery -> view_unit_economics")
        print("3. Build charts!")
        
    except Exception as e:
        print(f"❌ Error creating view: {e}")

if __name__ == "__main__":
    create_view()
