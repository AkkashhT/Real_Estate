# 🏠 HomeVal India — AI Property Price Predictor

A production-ready Indian residential property price prediction web app powered by an **XGBoost gradient-boosted regression model** trained on 18,000 realistic Indian property transactions.

## Model Performance
| Metric     | Value         |
|------------|---------------|
| R²         | 0.96          |
| MAE        | ₹18.59 Lakh   |
| MAPE       | ~11%          |
| Training   | 15,300 records|
| Features   | 30            |

---

## 🏙️ Supported Cities (22 cities, 11 states)

### Tier 1 — Metro Cities
Mumbai · Delhi · Bengaluru · Chennai · Hyderabad · Kolkata · Pune · Ahmedabad

### Tier 2 — Large Cities
Navi Mumbai · Gurugram · Noida · Thane · Surat · Jaipur · Lucknow · Kochi ·
Chandigarh · Indore · Coimbatore · Visakhapatnam · Nagpur · Bhopal

---

## Project Structure

```
homeval_india/
├── app.py                      # Flask app + REST API
├── train_model.py              # Data generation + model training
├── requirements.txt
├── data/
│   └── india_train_data.csv    # 18,000 training records
├── model/
│   ├── india_price_model.pkl   # Trained XGBoost model
│   ├── feature_columns.pkl
│   ├── label_encoders.pkl
│   ├── city_meta.pkl           # City metadata
│   └── model_metrics.pkl
├── templates/
│   └── index.html              # 4-tab Jinja2 template
└── static/
    ├── css/style.css           # Saffron + green Indian palette
    └── js/app.js               # Full frontend logic
```

---

## ⚡ Quick Start

```bash
# 1. Unzip and enter folder
cd homeval_india

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Model is pre-trained — just run:
python app.py

# 5. Open browser
# http://localhost:5000
```

> **Re-train** (optional): `python train_model.py`

---

## 🔌 API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| `GET`  | `/` | Main UI |
| `POST` | `/api/predict` | Predict property price |
| `GET`  | `/api/city/<name>` | City market data |
| `GET`  | `/api/cities` | All 22 cities summary |
| `POST` | `/api/comps` | Comparable listings |
| `GET`  | `/api/model_info` | Model metadata |

### Example: POST /api/predict

```json
{
  "city": "Bengaluru",
  "locality_tier": "Good / Central",
  "bhk": 3,
  "carpet_area": 1350,
  "bathrooms": 3,
  "balconies": 2,
  "parking": 1,
  "year_built": 2018,
  "prop_type": "Apartment / Flat",
  "condition": "Good",
  "furnishing": "Semi-Furnished",
  "floor_cat": "Mid Floor (4–9)",
  "total_floors": 15,
  "near_metro": 1,
  "has_lift": 1,
  "has_security": 1,
  "has_gym": 1,
  "has_pool": 0,
  "has_clubhouse": 1,
  "is_gated": 1,
  "has_power_backup": 1,
  "vastu_compliant": 0,
  "near_highway": 0
}
```

### Response
```json
{
  "success": true,
  "estimate": 14250000,
  "estimate_fmt": "₹1.43 Cr",
  "low": 12967000,
  "low_fmt": "₹1.30 Cr",
  "mid_fmt": "₹1.38 Cr",
  "high_fmt": "₹1.62 Cr",
  "confidence": 83,
  "psf": 10556,
  "city_info": {
    "state": "Karnataka",
    "base_psf": 12000,
    "yoy": 12.4,
    "rental_yield": 3.8,
    "dom": 30
  }
}
```

---

## 🎛️ Features

### 🏠 Valuation Tab
- BHK selector (1–5 BHK) with auto area suggestion
- State → City cascading dropdown
- 30-feature ML prediction (carpet area, BHK, floor, furnishing, society amenities, metro proximity…)
- Value driver breakdown with ±% contribution bars
- Comparable listings for the selected city
- City market pulse (₹/sqft, DOM, YoY growth, rental yield)

### 📊 EMI Calculator
- Monthly EMI with Indian bank rates
- Section 24(b) tax benefit calculation (up to ₹2L deduction)
- Effective post-tax EMI cost
- Amortization schedule chart
- Current rates from SBI, HDFC, ICICI, Axis, Kotak, LIC HFL

### 📈 City Trends
- Price trend chart (1Y / 3Y / 5Y) for selected city
- Top 12 cities ₹/sqft comparison (horizontal bar)
- YoY growth ranking for all 22 cities
- Rental yield comparison
- Full 22-city market summary table

### 📄 Valuation Report
- Printable full-page report
- Property details, condition, valuation range, market context
- RERA disclaimer

---

## 🚀 Production Deployment

```bash
# Gunicorn (Linux/Mac)
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# With Nginx reverse proxy
# proxy_pass http://127.0.0.1:5000;
```

---

## ⚠️ Disclaimer
HomeVal India provides ML-based statistical estimates. Results are **not** a registered property valuation under the RERA Act or any legal instrument. Consult a RERA-registered agent or certified valuer for official valuations. Market data is approximate and based on 2024 aggregates.

aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
