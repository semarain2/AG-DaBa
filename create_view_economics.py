from google.cloud import bigquery
import os

# CONFIG
PROJECT_ID = "da-analytic-403409"
DATASET_ID = "MoiSklad_Sync"
SERVICE_ACCOUNT_FILE = "e:\\AG\\Big Query Da analytic\\da-analytic-403409-510006325916.json"

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = SERVICE_ACCOUNT_FILE
client = bigquery.Client()

def get_columns(table_name):
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    try:
        table = client.get_table(table_id)
        return [f.name for f in table.schema]
    except:
        return []

print("🔎 Checking Columns...")
demand_cols = get_columns("brv_demand")
demand_pos_cols = get_columns("brv_demand_positions")
assortment_cols = get_columns("brv_assortment")

print(f"Demand Cols: {demand_cols}")
print(f"Demand Pos Cols: {demand_pos_cols}")
print(f"Assortment Cols: {assortment_cols}")

# BASED ON COLUMNS, GENERATE SQL
view_query = f"""
CREATE OR REPLACE VIEW `{PROJECT_ID}.{DATASET_ID}.view_unit_economics` AS
SELECT 
    d.moment as sale_date,
    d.name as doc_number,
    d.agent.name as client_name,
    d.organization.name as org_name,
    p.assortment.name as product_name,
    p.quantity,
    p.price / 100.0 as price, 
    (p.quantity * p.price / 100.0) as revenue,
    
    -- Cost Logic (Try to find cost, else 0)
    -- IF cost exists in positions, use it. Else linked to assortment buyPrice?
    -- For now placeholder:
    0.0 as cost,
    0.0 as margin
    
FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand` d
JOIN `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` p ON p.entity_id = d.id
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_assortment` a ON p.assortment.id = a.id
"""

print("\n🚀 PROPOSED VIEW SQL:")
print(view_query)
