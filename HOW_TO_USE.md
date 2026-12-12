# How to use the warehouse app

## Start the app on Windows

From the project folder, activate the existing virtual environment and run Streamlit in PowerShell.

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

If this is your first time setting up the project, create the environment first with `py -m venv .venv`. After activation, install the dependencies with `python -m pip install -r requirements.txt`.

If PowerShell blocks the activation script, use the virtual environment directly.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [the local app](http://localhost:8501). The built-in demo opens automatically.

## Upload a CSV from another warehouse

1. In the sidebar, under **Dataset**, change **Data source** to **Upload CSV**.
2. Drag a `.csv` file onto **Warehouse data CSV** or click **Browse files**. Extract a ZIP archive before choosing its CSV.
3. Under **Date fields**, choose **Date column** or **Year and month columns**. Confirm the suggested fields or select the matching headers. For ambiguous dates such as `05/02/2025`, enter `%d/%m/%Y` if the first number is the day.
4. Under **Demand or sales column**, choose the numeric value to analyze, such as units sold, order quantity, or cases shipped. Use the same quantity units for demand and stock if you plan to calculate reorder points.
5. Choose **Detect automatically** under **Reporting period**, or select **Daily**, **Weekly (ends Sunday)**, or **Monthly** to match the data.
6. Open **Optional columns** and map the fields you have. Leave unavailable fields at **Select column**.
7. Click **Use this dataset**. Check **Active dataset**, record count, and date range in the sidebar before opening an analysis page.

| App field | Example headers | What it enables |
| --- | --- | --- |
| **Date column** or **Year and month columns** | `date`, `Order Date`, or `YEAR` and `MONTH` | Places records in reporting periods. |
| **Demand or sales column** | `demand`, `Units_Sold`, `Order_Demand` | Supplies the target for analytics and forecasting. |
| **Product or SKU** | `product_id`, `SKU_ID`, `ITEM CODE` | Enables product-specific forecasts and, with two or more products, segmentation. |
| **Warehouse or store** | `warehouse_id`, `Warehouse`, `store_id` | Keeps each warehouse or store separate in product-location history. |
| **Unit price** and **Promotion flag** | `price`, `Unit_Price`, `promotion`, `Promotion_Flag` | Adds price and promotions to the analysis where data is available. Promotion comparisons need records in both states. |
| **Current stock** and **Lead time in days** | `current_stock`, `Inventory_Level`, `lead_time_days`, `Supplier_Lead_Time_Days` | Enables safety stock, reorder points, and the what-if simulator. |

Demand rows in the same reporting period, product, and location are summed. The app reports skipped rows with invalid dates or quantities and keeps absent periods as gaps. When no product or location field is mapped, it uses an overall group for that dimension. Apply a new mapping after changing the fields. Switch back to **Built-in demo** to restore the sample dataset.

### Try a prepared file

| File in `data/prepared/` | Mapping and result |
| --- | --- |
| `supply_chain_inventory_daily.csv` | Select **Daily**. Map `date`, `demand`, `product_id`, and `warehouse_id`. Map `current_stock`, `lead_time_days`, `price`, and `promotion` to enable the broadest set of features. This is a synthetic dataset. |
| `historical_product_demand_daily.csv` | Select **Daily** and use `date`, `demand`, `product_id`, and `warehouse_id`. The target is net order demand, including negative adjustments. |
| `montgomery_warehouse_sales_monthly.csv` | Select **Monthly** and use `date`, `demand`, and `product_id`. The target is net cases sold. The sidebar shows gaps between months with observations. |

The prepared CSVs are local files. Their sources and transformations are listed in the [prepared data notes](data/prepared/README.md).

### Try a small CSV without the prepared files

Save the example below as `example_warehouse.csv`. Select **Daily**, map `Order Date` to **Date column**, `Units Sold` to **Demand or sales column**, and `SKU` to **Product or SKU**. The file has six days and two products, enough to try forecasting and segmentation.

```csv
Order Date,SKU,Units Sold
2025-02-01,ITEM-007,12
2025-02-01,ITEM-015,5
2025-02-02,ITEM-007,14
2025-02-02,ITEM-015,7
2025-02-03,ITEM-007,11
2025-02-03,ITEM-015,4
2025-02-04,ITEM-007,16
2025-02-04,ITEM-015,6
2025-02-05,ITEM-007,13
2025-02-05,ITEM-015,4
2025-02-06,ITEM-007,15
2025-02-06,ITEM-015,8
```

## Use the analysis pages

- **Dashboard** shows demand over time, leading products and locations, and promotion comparisons when available.
- **Demand Forecasting** compares models on the newest historical periods. Check the lowest RMSE, then use **Filter by Product** and **View Forecast Data** to inspect the forecast. Forecasting needs at least five distinct reporting periods. The horizon is 30 days, four weeks, or three months, depending on the selected period.
- **Inventory Optimization** shows current stock, safety stock, and reorder points. Uploaded data uses the latest stock snapshot per product and location. A product at or below its reorder point is flagged for review.
- **What-If Simulator** lets you change demand growth, lead time, and service level. Compare the before and after values under **Comparison Table** or **Visual Comparison**. Current stock stays fixed during a scenario.
- **Product Segmentation** groups products by demand volume and variability. Use the chart for patterns and the table to check an individual product.
- **Anomaly Detection** flags unusual records such as demand spikes or drops. Use the timeline and recent alerts to find records to investigate. A flag identifies an unusual observation and leaves its cause open.
- **Executive Report** summarizes the active dataset and analysis. Click **Download Report (.md)** or **Download Report (.txt)** to save it.

## Use the warehouse assistant

**AI Assistant** works with built-in inventory answers. To enable Gemini, put your key in `.env` next to `app.py`. Create `.env` from `.env.example` if it is missing.

```dotenv
GEMINI_API_KEY=your_key_here
```

Open **AI Assistant** and try **Which products should be reordered?** or **Which are the top selling products?** Ask **What is the weather forecast tomorrow?** to see the assistant redirect an unrelated question. The assistant checks scope before sending an eligible question and a bounded summary to Gemini. It uses local inventory answers when the key is missing or a request fails. Switching datasets starts a fresh chat.

## Common problems

| What you see | What to check |
| --- | --- |
| **Built-in demo** is still active after upload | Check the two required mappings and click **Use this dataset**. Read any error under the upload form. |
| The dates are in the wrong order or month | Check the date field and enter the correct date format. For separate month and year fields, select **Year and month columns**. |
| Forecasting asks for more history | Supply at least five dates at the selected reporting frequency. Five rows can still represent one period. |
| Inventory or the simulator asks for more fields | Map current stock and supplier lead time in days. Check the latest record for each product and location. |
| The assistant uses local rules | Check `.env` and internet access if you want Gemini. The quick questions also work with local rules. |

For a timed walkthrough, talking points, and likely questions, see the [classroom demonstration guide](CLASSROOM_DEMO.md).
