"""
app.py — HomeVal India
Flask web application with REST API for Indian house price prediction.
Run:  python app.py
Open: http://localhost:5000
"""

from flask import Flask, render_template, request, jsonify
import joblib, numpy as np, os

app = Flask(__name__)

# ── Load Model Artefacts ──────────────────────────────────────
MODEL_DIR    = os.path.join(os.path.dirname(__file__), "model")
model        = joblib.load(os.path.join(MODEL_DIR, "india_price_model.pkl"))
feature_cols = joblib.load(os.path.join(MODEL_DIR, "feature_columns.pkl"))
label_enc    = joblib.load(os.path.join(MODEL_DIR, "label_encoders.pkl"))
city_meta    = joblib.load(os.path.join(MODEL_DIR, "city_meta.pkl"))
metrics      = joblib.load(os.path.join(MODEL_DIR, "model_metrics.pkl"))

print(f"✓ India Model loaded | R²={metrics['r2']}  MAE=₹{metrics['mae_lakh']}L  MAPE={metrics['mape']}%")

# ── Full India Market Data ────────────────────────────────────
INDIA_CITY_DATA = {
    "Mumbai": {
        "state": "Maharashtra", "base_psf": 22000, "tier": 1,
        "avg_price_2bhk": 18500000, "yoy": 8.2,  "rental_yield": 2.8,
        "dom": 45, "localities": ["Bandra","Andheri","Juhu","Powai","Worli","Dadar","Malad","Borivali"],
    },
    "Delhi": {
        "state": "Delhi", "base_psf": 15000, "tier": 1,
        "avg_price_2bhk": 12000000, "yoy": 6.5, "rental_yield": 3.1,
        "dom": 38, "localities": ["Dwarka","Rohini","Vasant Kunj","Saket","Lajpat Nagar","Karol Bagh"],
    },
    "Bengaluru": {
        "state": "Karnataka", "base_psf": 12000, "tier": 1,
        "avg_price_2bhk": 9500000, "yoy": 12.4, "rental_yield": 3.8,
        "dom": 30, "localities": ["Whitefield","Koramangala","Indiranagar","HSR Layout","Electronic City","Hebbal"],
    },
    "Chennai": {
        "state": "Tamil Nadu", "base_psf": 9500, "tier": 1,
        "avg_price_2bhk": 7500000, "yoy": 7.1, "rental_yield": 3.2,
        "dom": 42, "localities": ["Anna Nagar","Adyar","Velachery","Porur","Perambur","Tambaram"],
    },
    "Hyderabad": {
        "state": "Telangana", "base_psf": 9000, "tier": 1,
        "avg_price_2bhk": 7200000, "yoy": 14.6, "rental_yield": 3.5,
        "dom": 28, "localities": ["Gachibowli","Kondapur","Madhapur","Banjara Hills","Jubilee Hills","Kukatpally"],
    },
    "Kolkata": {
        "state": "West Bengal", "base_psf": 7500, "tier": 1,
        "avg_price_2bhk": 5800000, "yoy": 4.8, "rental_yield": 3.6,
        "dom": 50, "localities": ["Salt Lake","New Town","Tollygunge","Ballygunge","Howrah","Rajarhat"],
    },
    "Pune": {
        "state": "Maharashtra", "base_psf": 10000, "tier": 1,
        "avg_price_2bhk": 8000000, "yoy": 10.2, "rental_yield": 3.4,
        "dom": 32, "localities": ["Kharadi","Wakad","Hadapsar","Baner","Hinjewadi","Viman Nagar"],
    },
    "Ahmedabad": {
        "state": "Gujarat", "base_psf": 6500, "tier": 1,
        "avg_price_2bhk": 5000000, "yoy": 9.3, "rental_yield": 4.0,
        "dom": 36, "localities": ["Bopal","SG Highway","Satellite","Prahlad Nagar","Thaltej","Gota"],
    },
    "Navi Mumbai": {
        "state": "Maharashtra", "base_psf": 14000, "tier": 2,
        "avg_price_2bhk": 11000000, "yoy": 9.8, "rental_yield": 3.0,
        "dom": 40, "localities": ["Kharghar","Panvel","Airoli","Belapur","Vashi","Ulwe"],
    },
    "Gurugram": {
        "state": "Haryana", "base_psf": 12500, "tier": 2,
        "avg_price_2bhk": 10000000, "yoy": 11.5, "rental_yield": 2.9,
        "dom": 35, "localities": ["DLF Phase 1-5","Golf Course Rd","Sohna Rd","Sector 56","Manesar"],
    },
    "Noida": {
        "state": "Uttar Pradesh", "base_psf": 10000, "tier": 2,
        "avg_price_2bhk": 7800000, "yoy": 13.2, "rental_yield": 3.3,
        "dom": 33, "localities": ["Sector 137","Sector 150","Greater Noida West","Sector 62","Sector 93"],
    },
    "Thane": {
        "state": "Maharashtra", "base_psf": 12000, "tier": 2,
        "avg_price_2bhk": 9500000, "yoy": 8.5, "rental_yield": 3.1,
        "dom": 38, "localities": ["Ghodbunder Rd","Majiwada","Pokhran Rd","Vasant Vihar","Kolshet"],
    },
    "Surat": {
        "state": "Gujarat", "base_psf": 5500, "tier": 2,
        "avg_price_2bhk": 4200000, "yoy": 7.8, "rental_yield": 4.2,
        "dom": 44, "localities": ["Vesu","Adajan","Pal","Althan","Dumas","Citylight"],
    },
    "Jaipur": {
        "state": "Rajasthan", "base_psf": 5000, "tier": 2,
        "avg_price_2bhk": 3800000, "yoy": 6.9, "rental_yield": 4.5,
        "dom": 48, "localities": ["Mansarovar","Vaishali Nagar","Jagatpura","Malviya Nagar","C-Scheme"],
    },
    "Lucknow": {
        "state": "Uttar Pradesh", "base_psf": 4500, "tier": 2,
        "avg_price_2bhk": 3500000, "yoy": 8.1, "rental_yield": 4.8,
        "dom": 50, "localities": ["Gomti Nagar","Hazratganj","Aliganj","Indira Nagar","Vibhuti Khand"],
    },
    "Kochi": {
        "state": "Kerala", "base_psf": 7000, "tier": 2,
        "avg_price_2bhk": 5500000, "yoy": 5.8, "rental_yield": 3.8,
        "dom": 55, "localities": ["Kakkanad","Edappally","Aluva","Thrippunithura","Palluruthy"],
    },
    "Chandigarh": {
        "state": "Punjab", "base_psf": 6800, "tier": 2,
        "avg_price_2bhk": 5400000, "yoy": 6.2, "rental_yield": 3.6,
        "dom": 42, "localities": ["Sector 17","Sector 35","Panchkula","Mohali","Zirakpur"],
    },
    "Indore": {
        "state": "Madhya Pradesh", "base_psf": 4200, "tier": 2,
        "avg_price_2bhk": 3200000, "yoy": 9.5, "rental_yield": 5.0,
        "dom": 40, "localities": ["Vijay Nagar","Super Corridor","Scheme 54","AB Road","Bhawarkua"],
    },
    "Coimbatore": {
        "state": "Tamil Nadu", "base_psf": 4800, "tier": 2,
        "avg_price_2bhk": 3800000, "yoy": 7.4, "rental_yield": 4.2,
        "dom": 46, "localities": ["RS Puram","Singanallur","Gandhipuram","Peelamedu","Saravanampatti"],
    },
    "Visakhapatnam": {
        "state": "Andhra Pradesh", "base_psf": 4500, "tier": 2,
        "avg_price_2bhk": 3600000, "yoy": 10.3, "rental_yield": 4.4,
        "dom": 44, "localities": ["Gajuwaka","MVP Colony","Madhurawada","Rushikonda","Seethammadhara"],
    },
    "Nagpur": {
        "state": "Maharashtra", "base_psf": 4200, "tier": 2,
        "avg_price_2bhk": 3300000, "yoy": 7.6, "rental_yield": 4.6,
        "dom": 48, "localities": ["Dharampeth","Sitabuldi","Wardha Road","MIHAN","Hingna"],
    },
    "Bhopal": {
        "state": "Madhya Pradesh", "base_psf": 3800, "tier": 2,
        "avg_price_2bhk": 2900000, "yoy": 8.0, "rental_yield": 5.2,
        "dom": 52, "localities": ["Arera Colony","MP Nagar","Kolar Road","Awadhpuri","Hoshangabad Rd"],
    },
}

def safe_encode(col, val):
    return int(label_enc.get(col, {}).get(str(val), 0))

def build_input_vector(data: dict) -> np.ndarray:
    year_built   = int(data.get("year_built", 2010))
    carpet_area  = int(data.get("carpet_area", 900))
    builtup_area = int(carpet_area * 1.27)
    bhk          = int(data.get("bhk", 2))
    bathrooms    = int(data.get("bathrooms", 2))
    balconies    = int(data.get("balconies", 1))
    parking      = int(data.get("parking", 1))
    total_floors = int(data.get("total_floors", 10))
    has_lift         = int(data.get("has_lift", 1))
    has_security     = int(data.get("has_security", 1))
    has_gym          = int(data.get("has_gym", 0))
    has_pool         = int(data.get("has_pool", 0))
    has_clubhouse    = int(data.get("has_clubhouse", 0))
    is_gated         = int(data.get("is_gated", 1))
    has_power_backup = int(data.get("has_power_backup", 1))
    vastu_compliant  = int(data.get("vastu_compliant", 0))
    near_metro       = int(data.get("near_metro", 0))
    near_highway     = int(data.get("near_highway", 0))

    floor_cat_val = data.get("floor_cat", "Mid Floor (4–9)")
    floor_ratio_map = {
        "High Floor (10+)": 0.9, "Mid Floor (4–9)": 0.6,
        "Low Floor (1–3)": 0.3,  "Ground Floor": 0.0,
    }

    age           = 2024 - year_built
    area_per_bhk  = carpet_area / bhk
    builtup_ratio = builtup_area / carpet_area
    bath_per_bhk  = bathrooms / bhk
    floor_ratio   = floor_ratio_map.get(floor_cat_val, 0.6)
    amenity_count = has_lift + has_security + has_gym + has_pool + has_clubhouse + is_gated + has_power_backup
    location_score= near_metro * 3 + near_highway

    row = {
        "bhk": bhk, "carpet_area": carpet_area, "builtup_area": builtup_area,
        "bathrooms": bathrooms, "balconies": balconies, "parking": parking,
        "total_floors": total_floors,
        "has_lift": has_lift, "has_security": has_security, "has_gym": has_gym,
        "has_pool": has_pool, "has_clubhouse": has_clubhouse, "is_gated": is_gated,
        "has_power_backup": has_power_backup, "vastu_compliant": vastu_compliant,
        "near_metro": near_metro, "near_highway": near_highway,
        "age": age, "area_per_bhk": area_per_bhk, "builtup_ratio": builtup_ratio,
        "bath_per_bhk": bath_per_bhk, "floor_ratio": floor_ratio,
        "amenity_count": amenity_count, "location_score": location_score,
        "city_enc":         safe_encode("city",         data.get("city", "Bengaluru")),
        "locality_tier_enc":safe_encode("locality_tier",data.get("locality_tier","Suburban")),
        "prop_type_enc":    safe_encode("prop_type",    data.get("prop_type","Apartment / Flat")),
        "condition_enc":    safe_encode("condition",    data.get("condition","Good")),
        "furnishing_enc":   safe_encode("furnishing",   data.get("furnishing","Unfurnished")),
        "floor_cat_enc":    safe_encode("floor_cat",    floor_cat_val),
    }
    return np.array([[row[f] for f in feature_cols]])


# ── INR Formatting Helpers ────────────────────────────────────
def fmt_inr(n):
    """Format number to Indian style: Lakh / Crore"""
    if n >= 1e7:
        return f"₹{n/1e7:.2f} Cr"
    elif n >= 1e5:
        return f"₹{n/1e5:.1f} L"
    else:
        return f"₹{n:,.0f}"


# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def index():
    cities_by_state = {}
    for city, info in INDIA_CITY_DATA.items():
        state = info["state"]
        cities_by_state.setdefault(state, []).append(city)
    return render_template("index.html",
                           cities=sorted(INDIA_CITY_DATA.keys()),
                           cities_by_state=cities_by_state,
                           metrics=metrics,
                           city_data_json=INDIA_CITY_DATA)


@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json()
        X    = build_input_vector(data)
        pred = float(model.predict(X)[0])
        pred = round(pred / 1000) * 1000  # round to nearest ₹1000

        extremeness = min(abs(np.log(pred / 8_000_000)) / 2.5, 0.14)
        confidence  = round((0.88 - extremeness) * 100)
        confidence  = max(72, min(91, confidence))

        low  = round(pred * 0.90 / 1000) * 1000
        mid  = round(pred * 0.97 / 1000) * 1000
        high = round(pred * 1.14 / 1000) * 1000

        carpet_area = int(data.get("carpet_area", 900))
        psf         = round(pred / carpet_area)

        city_info = INDIA_CITY_DATA.get(data.get("city", "Bengaluru"), {})

        return jsonify({
            "success":    True,
            "estimate":   pred,
            "low":        low,
            "mid":        mid,
            "high":       high,
            "confidence": confidence,
            "psf":        psf,
            "estimate_fmt": fmt_inr(pred),
            "low_fmt":      fmt_inr(low),
            "mid_fmt":      fmt_inr(mid),
            "high_fmt":     fmt_inr(high),
            "city_info":    city_info,
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/city/<city_name>")
def city_info(city_name):
    info = INDIA_CITY_DATA.get(city_name)
    if not info:
        return jsonify({"error": "City not found"}), 404
    return jsonify(info)


@app.route("/api/cities")
def all_cities():
    out = {}
    for city, info in INDIA_CITY_DATA.items():
        out[city] = {"state": info["state"], "tier": info["tier"], "base_psf": info["base_psf"]}
    return jsonify(out)


@app.route("/api/comps", methods=["POST"])
def comps():
    data        = request.get_json()
    price       = float(data.get("price", 5_000_000))
    carpet_area = int(data.get("carpet_area", 900))
    city        = data.get("city", "Bengaluru")
    bhk         = int(data.get("bhk", 2))
    localities  = INDIA_CITY_DATA.get(city, {}).get("localities", ["Locality"])

    rng       = np.random.RandomState(int(price) % 9999)
    variances = np.sort(rng.uniform(-0.13, 0.17, 5))
    result    = []
    for i, v in enumerate(variances):
        comp_price = round(price * (1 + v) / 1000) * 1000
        comp_area  = round(carpet_area * rng.uniform(0.85, 1.20) / 10) * 10
        days_ago   = int(rng.randint(7, 70))
        locality   = localities[i % len(localities)]
        floor_no   = int(rng.randint(1, 20))
        result.append({
            "address":  f"{bhk}BHK, {locality}, {city}",
            "floor":    f"Floor {floor_no}",
            "price":    comp_price,
            "price_fmt":fmt_inr(comp_price),
            "area":     comp_area,
            "days_ago": days_ago,
            "diff_pct": round(v * 100, 1),
        })
    return jsonify(result)


@app.route("/api/model_info")
def model_info():
    return jsonify({
        "algorithm":  "XGBoost Gradient Boosting Regressor",
        "r2":         metrics["r2"],
        "mae_lakh":   metrics["mae_lakh"],
        "mape":       metrics["mape"],
        "n_train":    metrics["n_train"],
        "n_features": metrics["n_features"],
        "cities":     len(INDIA_CITY_DATA),
        "features":   feature_cols,
    })


if __name__ == "__main__":
    print("\n🏠 HomeVal India — http://localhost:5000\n")
    app.run(debug=True, port=5000)


def ntng():
    return n;
