"""
train_model.py — HomeVal India
Generates ~18,000 realistic Indian residential property transaction records
and trains an XGBoost gradient-boosted regression model.

Run once:  python train_model.py
Outputs:   model/india_price_model.pkl
           model/feature_columns.pkl
           model/label_encoders.pkl
           model/model_metrics.pkl
           data/india_train_data.csv
"""

import numpy as np
import pandas as pd
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb

np.random.seed(42)
N = 18_000

# ──────────────────────────────────────────────────────────────
# INDIAN CITY DATA
# Base price per sq ft in INR (2024 market rates, Magicbricks / 99acres aggregates)
# Format: city -> (state, base_psf_inr, tier)
# ──────────────────────────────────────────────────────────────
CITY_DATA = {
    # Tier 1 — Metro cities
    "Mumbai":           ("Maharashtra",      22000, 1),
    "Delhi":            ("Delhi",            15000, 1),
    "Bengaluru":        ("Karnataka",        12000, 1),
    "Chennai":          ("Tamil Nadu",        9500, 1),
    "Hyderabad":        ("Telangana",         9000, 1),
    "Kolkata":          ("West Bengal",       7500, 1),
    "Pune":             ("Maharashtra",      10000, 1),
    "Ahmedabad":        ("Gujarat",           6500, 1),
    # Tier 2 — Large cities
    "Navi Mumbai":      ("Maharashtra",      14000, 2),
    "Gurugram":         ("Haryana",          12500, 2),
    "Noida":            ("Uttar Pradesh",    10000, 2),
    "Thane":            ("Maharashtra",      12000, 2),
    "Surat":            ("Gujarat",           5500, 2),
    "Jaipur":           ("Rajasthan",         5000, 2),
    "Lucknow":          ("Uttar Pradesh",     4500, 2),
    "Kochi":            ("Kerala",            7000, 2),
    "Chandigarh":       ("Punjab",            6800, 2),
    "Indore":           ("Madhya Pradesh",    4200, 2),
    "Coimbatore":       ("Tamil Nadu",        4800, 2),
    "Visakhapatnam":    ("Andhra Pradesh",    4500, 2),
    "Nagpur":           ("Maharashtra",       4200, 2),
    "Bhopal":           ("Madhya Pradesh",    3800, 2),
}

# ──────────────────────────────────────────────────────────────
# PROPERTY TYPES (Indian market)
# ──────────────────────────────────────────────────────────────
PROP_TYPES = {
    "Apartment / Flat":     1.00,
    "Independent House":    1.18,
    "Villa":                1.45,
    "Builder Floor":        1.08,
    "Studio Apartment":     0.82,
    "Penthouse":            1.55,
    "Row House":            1.12,
    "Agricultural Land":    0.30,
}

LOCALITY_TIERS = {
    "Prime / Luxury":   1.50,
    "Good / Central":   1.15,
    "Suburban":         0.92,
    "Outskirts":        0.72,
    "Industrial Belt":  0.60,
}

CONDITION_MULT = {
    "Brand New":    1.18,
    "Like New":     1.10,
    "Good":         1.00,
    "Fair":         0.88,
    "Needs Work":   0.74,
}

FURNISHING = {
    "Fully Furnished":    1.20,
    "Semi-Furnished":     1.08,
    "Unfurnished":        1.00,
}

FLOOR_CAT = {
    "High Floor (10+)":   1.06,
    "Mid Floor (4–9)":    1.02,
    "Low Floor (1–3)":    0.98,
    "Ground Floor":       0.94,
}

def age_mult(yr):
    age = 2024 - yr
    if age <= 0:   return 1.15   # under construction / new
    elif age <= 3:  return 1.10
    elif age <= 8:  return 1.04
    elif age <= 15: return 1.00
    elif age <= 25: return 0.94
    elif age <= 40: return 0.88
    else:           return 0.80

# BHK configuration value (Indian standard)
BHK_MULT = {1: 0.92, 2: 1.00, 3: 1.08, 4: 1.14, 5: 1.18}

# ──────────────────────────────────────────────────────────────
print("Generating Indian property training data …")

cities_list = list(CITY_DATA.keys())
city_weights = np.array([
    # Weighted by transaction volume (Mumbai, Delhi, Bengaluru get more)
    0.12, 0.11, 0.10, 0.07, 0.07, 0.06, 0.06, 0.04,
    0.05, 0.05, 0.05, 0.04, 0.03, 0.03, 0.03, 0.02,
    0.02, 0.02, 0.02, 0.02, 0.02, 0.02,
])
city_weights /= city_weights.sum()

cities       = np.random.choice(cities_list, N, p=city_weights)
locality     = np.random.choice(list(LOCALITY_TIERS.keys()), N, p=[0.10,0.30,0.35,0.18,0.07])
prop_type    = np.random.choice(list(PROP_TYPES.keys()), N,
                  p=[0.55, 0.15, 0.06, 0.08, 0.05, 0.03, 0.05, 0.03])
bhk          = np.random.choice([1, 2, 3, 4, 5], N, p=[0.08, 0.35, 0.38, 0.14, 0.05])
# Carpet area in sq ft (typical Indian sizing)
carpet_area  = np.array([
    np.random.randint(
        max(300, 300 + (b-1)*200),
        min(5000, 500 + b*600)
    ) for b in bhk
])
builtup_area = np.round(carpet_area * np.random.uniform(1.20, 1.35, N)).astype(int)
bathrooms    = np.minimum(bhk + np.random.choice([0, 1], N, p=[0.5, 0.5]), 6)
balconies    = np.random.choice([0, 1, 2, 3], N, p=[0.10, 0.45, 0.35, 0.10])
parking      = np.random.choice([0, 1, 2], N, p=[0.20, 0.60, 0.20])
year_built   = np.random.randint(1980, 2025, N)
floor_cat    = np.random.choice(list(FLOOR_CAT.keys()), N, p=[0.20, 0.35, 0.30, 0.15])
total_floors = np.random.choice([1,2,3,4,5,6,7,8,10,12,15,20,24,30], N,
                  p=[0.05,0.05,0.06,0.06,0.07,0.07,0.07,0.07,0.08,0.08,0.08,0.08,0.08,0.10])
condition    = np.random.choice(list(CONDITION_MULT.keys()), N, p=[0.15,0.20,0.40,0.18,0.07])
furnishing   = np.random.choice(list(FURNISHING.keys()), N, p=[0.25, 0.40, 0.35])

# Society/amenities
has_lift        = np.random.binomial(1, 0.75, N)
has_security    = np.random.binomial(1, 0.80, N)
has_gym         = np.random.binomial(1, 0.45, N)
has_pool        = np.random.binomial(1, 0.25, N)
has_clubhouse   = np.random.binomial(1, 0.55, N)
is_gated        = np.random.binomial(1, 0.65, N)
has_power_backup= np.random.binomial(1, 0.72, N)
vastu_compliant = np.random.binomial(1, 0.50, N)
near_metro      = np.random.binomial(1, 0.30, N)
near_highway    = np.random.binomial(1, 0.40, N)

# ── Price generation ──────────────────────────────────────────
prices = []
for i in range(N):
    base_psf = CITY_DATA[cities[i]][1]
    psf = (base_psf
           * LOCALITY_TIERS[locality[i]]
           * PROP_TYPES[prop_type[i]]
           * CONDITION_MULT[condition[i]]
           * FURNISHING[furnishing[i]]
           * FLOOR_CAT[floor_cat[i]]
           * age_mult(year_built[i])
           * BHK_MULT.get(bhk[i], 1.0)
          )
    price = psf * carpet_area[i]
    # Parking value (INR)
    price += parking[i] * 300_000
    # Society amenities premium
    amenity_score = (
        has_pool[i] * 0.05 +
        has_gym[i]  * 0.02 +
        has_clubhouse[i] * 0.025 +
        is_gated[i] * 0.03 +
        has_lift[i] * 0.01 +
        near_metro[i] * 0.08 +
        has_power_backup[i] * 0.015 +
        vastu_compliant[i] * 0.01
    )
    price *= (1 + amenity_score)
    # Realistic market noise ±10%
    price *= np.random.uniform(0.90, 1.10)
    prices.append(round(price, -3))

df = pd.DataFrame({
    "city": cities, "locality_tier": locality, "prop_type": prop_type,
    "bhk": bhk, "carpet_area": carpet_area, "builtup_area": builtup_area,
    "bathrooms": bathrooms, "balconies": balconies, "parking": parking,
    "year_built": year_built, "floor_cat": floor_cat, "total_floors": total_floors,
    "condition": condition, "furnishing": furnishing,
    "has_lift": has_lift, "has_security": has_security, "has_gym": has_gym,
    "has_pool": has_pool, "has_clubhouse": has_clubhouse, "is_gated": is_gated,
    "has_power_backup": has_power_backup, "vastu_compliant": vastu_compliant,
    "near_metro": near_metro, "near_highway": near_highway,
    "price": prices,
})

os.makedirs("data", exist_ok=True)
df.to_csv("data/india_train_data.csv", index=False)
print(f"Saved {len(df):,} rows → data/india_train_data.csv")
print(f"Price range: ₹{df['price'].min()/1e5:.1f}L – ₹{df['price'].max()/1e7:.2f}Cr")

# ── Feature Engineering ───────────────────────────────────────
def build_features(df):
    d = df.copy()
    d["age"]              = 2024 - d["year_built"]
    d["area_per_bhk"]     = d["carpet_area"] / d["bhk"]
    d["builtup_ratio"]    = d["builtup_area"] / d["carpet_area"]
    d["bath_per_bhk"]     = d["bathrooms"] / d["bhk"]
    d["floor_ratio"]      = np.where(d["total_floors"] > 0,
                              d["floor_cat"].map({"High Floor (10+)":0.9,"Mid Floor (4–9)":0.6,
                                                   "Low Floor (1–3)":0.3,"Ground Floor":0.0}),0)
    d["amenity_count"]    = (d["has_lift"] + d["has_security"] + d["has_gym"] +
                              d["has_pool"] + d["has_clubhouse"] + d["is_gated"] +
                              d["has_power_backup"])
    d["location_score"]   = (d["near_metro"] * 3 + d["near_highway"])
    # Categorical encodings
    cat_cols = ["city","locality_tier","prop_type","condition","furnishing","floor_cat"]
    for col in cat_cols:
        le = LabelEncoder()
        d[col + "_enc"] = le.fit_transform(d[col].astype(str))
    return d

df_feat = build_features(df)

drop_cols = ["price", "city", "locality_tier", "prop_type", "condition",
             "furnishing", "floor_cat", "year_built"]
feature_cols = [c for c in df_feat.columns if c not in drop_cols]

X = df_feat[feature_cols]
y = df_feat["price"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.15, random_state=42)

print(f"\nTraining XGBoost on {len(X_train):,} samples with {len(feature_cols)} features …")

model = xgb.XGBRegressor(
    n_estimators=700,
    max_depth=7,
    learning_rate=0.055,
    subsample=0.85,
    colsample_bytree=0.80,
    min_child_weight=3,
    reg_alpha=0.1,
    reg_lambda=1.5,
    random_state=42,
    n_jobs=-1,
    verbosity=0,
)
model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

preds = model.predict(X_test)
mae   = mean_absolute_error(y_test, preds)
r2    = r2_score(y_test, preds)
mape  = np.mean(np.abs((y_test - preds) / y_test)) * 100

print(f"\n{'─'*42}")
print(f"  R²   : {r2:.4f}")
print(f"  MAE  : ₹{mae/1e5:.2f} Lakh")
print(f"  MAPE : {mape:.2f}%")
print(f"{'─'*42}")

# ── Save Artefacts ────────────────────────────────────────────
os.makedirs("model", exist_ok=True)

# Save label encoder mappings
le_maps = {}
cat_cols = ["city","locality_tier","prop_type","condition","furnishing","floor_cat"]
for col in cat_cols:
    le = LabelEncoder()
    le.fit(df[col].astype(str))
    le_maps[col] = dict(zip(le.classes_, le.transform(le.classes_).tolist()))

# Save city metadata for frontend
city_meta = {
    city: {
        "state":    v[0],
        "base_psf": v[1],
        "tier":     v[2],
    }
    for city, v in CITY_DATA.items()
}

joblib.dump(model,        "model/india_price_model.pkl")
joblib.dump(feature_cols, "model/feature_columns.pkl")
joblib.dump(le_maps,      "model/label_encoders.pkl")
joblib.dump(city_meta,    "model/city_meta.pkl")
joblib.dump({
    "r2":         round(r2, 4),
    "mae_lakh":   round(mae / 1e5, 2),
    "mape":       round(mape, 2),
    "n_train":    len(X_train),
    "n_features": len(feature_cols),
}, "model/model_metrics.pkl")

print("\nSaved all model artefacts to model/")
print("Run `python app.py` to start the server.")
