# Prepared warehouse CSVs

These local CSVs come from the three downloads in `data/`. Each is a separate dataset. The files use ISO dates (`YYYY-MM-DD`), text product identifiers, and a numeric `demand` column. The table identifies what `demand` measures in each file. The CSVs are ignored by Git so they can stay in the local workspace.

| CSV | Rows | Period | Forecast target |
| --- | ---: | --- | --- |
| `supply_chain_inventory_daily.csv` | 91,250 | Jan 1 to Dec 30, 2024 | Daily units sold by SKU and warehouse |
| `historical_product_demand_daily.csv` | 634,553 | Jan 8, 2011 to Jan 9, 2017 | Daily net order demand by product and warehouse |
| `montgomery_warehouse_sales_monthly.csv` | 364,038 | Jun 2017 to Nov 2026 | Monthly net cases sold by item |

- **Supply chain inventory.** All 50 SKUs across five warehouses are included. Stock, supplier lead time, price, and promotion fields come from the synthetic source. `stockout_flag` is zero throughout the file. The source's precomputed forecast column was excluded so the output contains observations and operational fields. Original member `supply_chain_dataset1.csv` in `archive (1).zip`. [Kaggle dataset](https://www.kaggle.com/datasets/ziya07/high-dimensional-supply-chain-inventory-dataset)
- **Historical product demand.** Rows sharing a date, product and warehouse were summed. Parenthesized quantities were parsed as negative adjustments and included in the daily net totals. The 11,239 rows with missing dates remain available in the original and were excluded from the time series. No missing dates were filled. Original member `Historical Product Demand.csv` in `archive.zip`. [Kaggle dataset](https://www.kaggle.com/datasets/felixzhao/productdemandforecasting)
- **Montgomery County warehouse sales.** `YEAR` and `MONTH` were combined into the first day of each month. `WAREHOUSE SALES` measures cases sold to Montgomery County licensees and was parsed as a signed number. The export contains 29 observed months with gaps, including a gap from October 2020 to May 2026. Missing months were kept absent. Warehouse identifiers are unavailable at the published grain. The output includes all items and leaves the retail sales and retail transfer measures in the original `export.csv`. [County data portal](https://data.montgomerycountymd.gov/Community-Recreation/Warehouse-and-Retail-Sales/v76h-r7br)
