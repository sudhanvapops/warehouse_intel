# 🏭 AI-Powered Smart Warehouse Inventory Intelligence Platform

A hackathon-grade full-stack Streamlit application for intelligent inventory management, demand forecasting, anomaly detection, and AI-assisted decision making.

---

## 🚀 Quick Start

```bash
# 1. Clone the repo
git clone "https://github.com/sudhanvapops/warehouse_intel.git"
cd warehouse_intel

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```
.\.venv\Scripts\Activate.ps1
Open `http://localhost:8501` in your browser.

---

## 📁 Project Structure

```
warehouse_intel/
├── app.py                     # Main entry point & routing
├── requirements.txt
├── data/
│   ├── inventory_demand_forecasting_dataset.csv
│   └── prepared/              # Local downloads prepared for CSV upload
├── views/
│   ├── dashboard.py           # KPIs & demand visualizations
│   ├── dataset_upload.py      # Sidebar upload and column mapping
│   ├── inventory.py           # Optimization engine
│   ├── forecasting.py         # ML demand forecasting
│   ├── segmentation.py        # K-Means product clustering
│   ├── anomalies.py           # Isolation Forest anomaly detection
│   ├── simulator.py           # What-If scenario simulator
│   ├── assistant.py           # AI chat assistant
│   └── report.py              # Executive report generator
├── src/
│   ├── data_loader.py         # Data loading + simulated columns
│   ├── dataset_upload.py      # CSV parsing and normalization
│   ├── inventory_optimizer.py # Safety stock & ROP calculations
│   ├── forecasting.py         # Model training & evaluation
│   ├── clustering.py          # Product segmentation
│   ├── anomaly_detection.py   # Isolation Forest detection
│   ├── report_generator.py    # Markdown report generation
│   └── ai_assistant.py        # LLM-ready Q&A module
└── README.md
```

---

## 🎯 Features

| Feature | Method | Description |
|---------|--------|-------------|
| Inventory Analytics | Pandas + Plotly | KPIs, trends, promotion analysis |
| Inventory Optimization | Statistical (Z-score) | Safety stock, ROP, reorder alerts |
| Demand Forecasting | LR / Random Forest / XGBoost | Daily, weekly, or monthly model comparison and forecast |
| Product Segmentation | K-Means | Up to three demand segments |
| Anomaly Detection | Isolation Forest | Demand spikes, drops, abnormal patterns |
| What-If Simulator | Parametric recalculation | Instant scenario modeling |
| AI Assistant | Gemini API + rule-based fallback | Natural language inventory Q&A |
| Executive Report | Auto-generated Markdown | Downloadable business summary |

---

## 📊 Use your own warehouse CSV

1. In the sidebar under **Dataset**, choose **Upload CSV**. Drag in a file or click **Browse files**.
2. Confirm the suggested date and demand columns. You can also use separate year and month columns, set a date format, or choose daily, weekly, or monthly reporting.
3. Under **Optional columns**, map any product/SKU, warehouse/location, price, promotion, current stock, and lead time fields. Confirm that the selected demand column represents what you want to predict, such as units sold or cases shipped.
4. Select **Use this dataset**. Every page now uses the selected file. Choose **Built-in demo** whenever you want to switch back.

Each upload is analyzed independently. A CSV needs a recognizable date and a numeric target. Grouping uses the selected product and location columns when present. Transactions within one period and group are summed, and periods absent from the CSV remain missing. Sales adjustments with negative values are retained. For reorder calculations, map demand in the same units as stock on hand.

Forecasting needs at least five distinct periods. Segmentation needs two or more products. Reorder analysis and the what-if simulator use mapped stock and lead-time fields. Promotion comparisons require both promotion states. The pages explain when the selected file lacks the necessary data.

The three downloaded examples were prepared under `data/prepared/`. See the [prepared data notes](data/prepared/README.md) for filenames, sources, and transformations.

### Built-in demo dataset

- **Records:** 4,380 rows
- **Columns:** date, store_id, product_id, price, promotion, demand
- **Products:** A, B, C, D
- **Stores:** 3 stores
- **Period:** January 1 to December 30, 2024

### Simulated Columns (Assumptions)

| Column | Simulation | Assumption |
|--------|-----------|------------|
| `current_stock` | Uniform random 20–200 per product-store | Represents snapshot stock at analysis time |
| `lead_time_days` | Uniform random 3–14 per product | Typical supplier lead time range |

---

## 🤖 AI Assistant

To enable Gemini, copy `.env.example` to `.env` next to `app.py`. Set `GEMINI_API_KEY` to your [Google AI Studio API key](https://aistudio.google.com/apikey), then open **AI Assistant** in the sidebar.

The assistant is limited to questions about the selected warehouse dataset. It screens questions locally before sending a question and a bounded inventory summary to Gemini. If the key is missing or Gemini is unavailable, local rules answer supported warehouse questions. Switching datasets starts a new chat.

---

## 🛠️ Tech Stack

- **Streamlit** — UI framework
- **Pandas / NumPy** — Data processing
- **Plotly** — Interactive charts
- **Scikit-learn** — Linear Regression, Random Forest, K-Means, Isolation Forest
- **XGBoost** — Gradient boosting forecast model

---

## 📈 Model Performance

Models are evaluated on the most recent 20% of observed periods, using at least two periods for evaluation. The lowest-RMSE model is refit on the full history. Forecasts cover the next 30 days, four weeks, or three months at the selected reporting frequency. When included in the model, the last recorded price is carried forward and future promotions default to off.

---

*Built for hackathon. Production-ready architecture.*
