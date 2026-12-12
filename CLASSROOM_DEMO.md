# Smart Warehouse Intelligence — classroom demonstration

**Project in one sentence.** A Streamlit app that turns a warehouse CSV into demand forecasts, reorder alerts, product segments, anomaly views, and a downloadable planning report.

## Opening script

> A warehouse team needs to know which products are moving fastest, what demand might look like next month, and when stock needs to be reordered. Those answers are often spread across spreadsheets. This app brings them into one place. I'll first show the built-in dataset, then use a CSV from a separate warehouse dataset to show how the same pages adapt to different columns and inventory records.

## What the project does

The user selects a dataset in the sidebar. For an upload, the app maps the CSV headers to fields such as date, demand, SKU, and warehouse. It combines transactions within the same period, product, and location, then uses that dataset across all eight pages. A classroom example uses the bundled dataset for a quick tour and a prepared synthetic supply-chain CSV to show the full upload flow.

| Feature | What to show the class | Warehouse decision it supports |
| --- | --- | --- |
| **Dashboard** | Total demand, demand over time, leading products and locations, and promotion comparison when available. | Identify where demand is concentrated and when it changes. |
| **Inventory Optimization** | Current stock, safety stock, reorder point, and products requiring reorder. | Decide which products need replenishment review. |
| **Demand Forecasting** | Model comparison, projected demand curve, product filter, and detailed forecast table. | Plan purchasing or capacity for upcoming periods. |
| **Product Segmentation** | Fast-, medium-, and slow-moving groups when the data supports three clusters. | Prioritize attention by demand volume and variability. |
| **Anomaly Detection** | Unusual records, demand spikes and drops, and recent alerts. | Find records worth checking for an event, stock issue, or data error. |
| **What-If Simulator** | Before and after reorder points when demand, supplier lead time, or service level changes. | Estimate the impact of higher demand or delayed deliveries. |
| **AI Assistant** | A warehouse question, a dataset-grounded answer, and a redirect for an unrelated question. | Get a quick explanation of the warehouse metrics. |
| **Executive Report** | A preview and a Markdown or plain-text download. | Share a summary of the dataset, findings, and action items. |

## Set up before class

- Open PowerShell in the project folder and run `.\.venv\Scripts\python.exe -m streamlit run app.py`. Open [the local app](http://localhost:8501) and leave **Built-in demo** active. The [usage guide](HOW_TO_USE.md) includes first-time setup and activation commands.
- Keep `data/prepared/supply_chain_inventory_daily.csv` ready in your file picker. The local prepared files and their sources are listed in the [prepared data notes](data/prepared/README.md). The small sample CSV in the [usage guide](HOW_TO_USE.md#try-a-small-csv-without-the-prepared-files) also demonstrates header mapping if the prepared file is unavailable.
- Open **Demand Forecasting** once to rehearse where the model comparison and forecast chart appear. A new dataset trains its own models on the first visit to a page that needs them.
- If you plan to show Gemini, configure your key in `.env` before screen sharing. The assistant can demonstrate warehouse answers and off-topic rejection with local rules if internet access is unavailable.

## Seven-minute walkthrough

| Time | Do this on screen | Say or point out |
| --- | --- | --- |
| **0:00–0:45** | Open **Dashboard** on **Built-in demo**. | “This dataset has 4,380 records, four products and three stores. The total recorded demand is 273,977 units. The demo simulates stock levels and supplier lead times.” |
| **0:45–1:45** | Open **Demand Forecasting**. Point to the model comparison, switch **Filter by Product** to `Product_D`, and show the chart. | “We compare models on newer historical periods. The lowest test RMSE wins. The daily dataset produces a 30-day forecast.” |
| **1:45–2:45** | Open **Inventory Optimization**, then **What-If Simulator**. Set demand increase to **20%**, supplier lead time to **14 days**, and service level to **95%**. | “The current stock stays fixed during the scenario. For `Product_A`, the reorder point moves from 476 to 1,232 units with these two changes. The warehouse needs a larger buffer because it expects more demand and has to wait longer for replenishment.” |
| **2:45–3:40** | Open **Product Segmentation** and **Anomaly Detection**. Choose one segment and one flagged observation. | “Segmentation describes patterns across products. Anomaly detection finds individual records to investigate. A spike alone leaves its cause open.” |
| **3:40–5:10** | Return to **Dashboard**. Choose **Dataset → Upload CSV**, select `supply_chain_inventory_daily.csv`, confirm the mapping, and click **Use this dataset**. | “Now the sidebar shows 91,250 records, 50 SKUs and five warehouses. This is a separate synthetic dataset with stock and lead-time fields. The same pages use its history and mappings.” |
| **5:10–6:10** | Open **AI Assistant**. Click **Which products should be reordered?** Then type **What is the weather forecast tomorrow?** | “The assistant uses the selected warehouse's measurements. The second question is outside its scope, so it redirects the user to warehouse topics.” |
| **6:10–7:00** | Open **Executive Report** and click **Download Report (.md)**. | “The report captures the selected dataset, observed date range, model comparison, inventory findings, and recommendations.” |

If time is short, show **Dashboard → Demand Forecasting → Upload CSV → AI Assistant** and point to the other pages in the sidebar.

## How it works

```mermaid
flowchart LR
    demo["Built-in demo"] --> dataset["Active dataset in the session"]
    upload["CSV upload"] --> mapping["Map columns and aggregate by period"]
    mapping --> dataset
    dataset --> analysis["Forecasting, inventory, segmentation and anomalies"]
    analysis --> pages["Dashboards, simulator and report"]
    analysis --> assistant["Warehouse assistant with local rules and optional Gemini"]
```

| Component | Implementation |
| --- | --- |
| App and navigation | Python and Streamlit. `app.py` routes pages, selects the active dataset, and reuses results within the session. |
| Data and charts | Pandas and NumPy for parsing, aggregation, and calculations. Plotly for interactive charts. |
| Forecasting | Linear Regression, Random Forest, and XGBoost. Inputs include calendar features, product and location identifiers, and usable price or promotion values when mapped. |
| Inventory calculations | Safety stock uses an estimate based on demand variability, lead time, and a service-level factor. The reorder point adds expected demand during lead time to the safety stock. |
| Product segmentation | K-Means clusters standardized total demand, average demand, and demand variability into up to three groups. |
| Anomaly detection | Isolation Forest flags unusual demand records, with price or promotion included when usable. The app labels flagged records as a spike, drop, or other abnormal pattern. |
| Assistant | Local checks screen questions for warehouse scope. Gemini, when enabled, receives the question and a limited summary and must mark the answer as in scope. Local rules supply common answers if Gemini is unavailable. |

### Explain the forecast scores

- **MAE** is the average size of the error in the same units as the target. An MAE of 20.68 means an average absolute error of about 21 units per evaluated record in the built-in example.
- **RMSE** also uses the target's units and gives larger misses more weight. The app selects the lowest test RMSE and then retrains that model on the full history.
- **R²** compares predictions with a mean-based baseline. A value near zero indicates limited improvement over that baseline. It is a score, so avoid presenting it as a percentage of forecast accuracy.

The most recent 20% of observed periods, with at least two periods, are held out for evaluation. In a reference run on the built-in demo, Linear Regression had an RMSE of **24.03**, an MAE of **20.68**, and an R² of **0.0564**. Read the results shown on your screen if they differ. Daily forecasts cover **30 days**, weekly forecasts cover **four weeks**, and monthly forecasts cover **three months**.

## Questions you may get

| Question | Short answer |
| --- | --- |
| **Can it work with a different warehouse?** | Yes. Upload that warehouse's CSV, map the date and numeric target, and the app analyzes that file independently. Product and location mappings add detail when available. |
| **What if the CSV only has dates and quantity?** | It can show an overall demand trend and forecast once there are at least five distinct reporting periods. Reorder analysis also needs stock and lead time, and segmentation needs at least two products. |
| **Why hold out the most recent periods?** | That matches the forecasting task. In practice, a model learns from older observations and predicts a later period. |
| **Does the forecast know about upcoming promotions?** | When the model uses price and promotion data, it carries forward the last observed price and assumes future promotions are off. Treat a future campaign as a separate planning assumption. |
| **Why can a reorder point increase when demand increases?** | More stock may be consumed while the next shipment is in transit. Higher demand variability or longer lead time also increases the buffer calculation. |
| **What does Gemini see?** | For an eligible question, the app sends the question and a limited set of warehouse measurements. It substitutes reference IDs for product labels in the summary. The API key is read from server-side `.env`. |
| **Is the example inventory live?** | The built-in stock and lead times are simulated. The prepared supply-chain example is synthetic. An uploaded file reflects its own dates and recorded values. |

## Verification and credits

All eight pages were checked with the built-in dataset and the prepared supply-chain upload. The other two prepared files were tested for daily and monthly forecasts, and a separate weekly example was used to verify the four-week horizon. Assistant checks covered approved warehouse questions, unrelated questions, and fallback behavior. Live Gemini checks used an invented summary.

The starting project is [warehouse_intel by sudhanvapops](https://github.com/sudhanvapops/warehouse_intel). This feature branch adds CSV upload and column mapping, dataset-aware analysis, chronological forecast evaluation, and warehouse-only guardrails for the assistant. The prepared files and their original publishers are listed in the [data notes](data/prepared/README.md).

## Closing line

> The same workflow turns a warehouse export into a picture of current demand, a forecast of upcoming demand, and a set of stock decisions we can review before placing an order.
