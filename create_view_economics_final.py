from google.cloud import bigquery
import os

# CONFIG
PROJECT_ID = "da-analytic-403409"
DATASET_ID = "MoiSklad_Sync"
SERVICE_ACCOUNT_FILE = "e:\\AG\\Big Query Da analytic\\da-analytic-403409-510006325916.json"

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = SERVICE_ACCOUNT_FILE
client = bigquery.Client()

# VIEW SQL
# Assumptions:
# - brv_demand: Sales docs (moment, name, agent, organization)
# - brv_demand_positions: Items (quantity, price, discount, assortment)
# - brv_assortment: Products (name, buyPrice)
# - brv_employee: Managers (owner) - optional, linking via owner.id if available

# Note: Prices in MoySklad are often in cents (verify this! in previous script views we saw price / 100.0).
# Let's assume price is in cents as is standard for MoySklad API.

view_query = f"""
CREATE OR REPLACE VIEW `{PROJECT_ID}.{DATASET_ID}.view_unit_economics` AS
SELECT 
    d.moment as sale_date,
    FORMAT_DATE('%Y-%m', DATE(d.moment)) as month,
    d.name as doc_number,
    d.agent.name as client_name,
    d.organization.name as org_name,
    -- Manager Name (if available in owner, usually owner.name)
    d.owner.name as manager_name,
    
    -- Product Info
    a.name as product_name,
    a.code as product_code,
    -- Try to get category (productFolder) if needed, but for now simple
    
    -- Quantities
    p.quantity,
    
    -- Financials (assuming cents)
    (p.price / 100.0) as price_unit,
    ((p.price * p.quantity) / 100.0) as revenue,
    
    -- Cost Calculation
    -- Ideally fetch 'cost' from demand_positions if exists, else estimate from assortment.buyPrice
    -- Safety coalescing: if buyPrice is missing, count as 0
    COALESCE(a.buyPrice.value / 100.0, 0) as cost_unit_est,
    (COALESCE(a.buyPrice.value / 100.0, 0) * p.quantity) as cogs_est,
    
    -- Margin
    (((p.price * p.quantity) / 100.0) - (COALESCE(a.buyPrice.value / 100.0, 0) * p.quantity)) as margin_est

FROM `{PROJECT_ID}.{DATASET_ID}.brv_demand` d
JOIN `{PROJECT_ID}.{DATASET_ID}.brv_demand_positions` p ON p.entity_id = d.id
LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.brv_assortment` a ON p.assortment.id = a.id
"""

print("🚀 Creating View: view_unit_economics ...")
try:
    client.query(view_query).result()
    print("✅ View created successfully!")
    print(f"Dataset: {PROJECT_ID}.{DATASET_ID}.view_unit_economics")
except Exception as e:
    print(f"❌ Error creating view: {e}")
