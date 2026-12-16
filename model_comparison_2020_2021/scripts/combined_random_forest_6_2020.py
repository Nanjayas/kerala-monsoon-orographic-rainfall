
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    r2_score,
    mean_squared_error,
    mean_absolute_error
)

BASE = Path.home() / "kerala_project"
OUT = BASE / "figures/combined_models_2020"
OUT.mkdir(parents=True, exist_ok=True)

# -------------------------------------
# 1. Load SAME 2020 training dataset
# -------------------------------------

df = pd.read_csv(
    OUT / "training_table_JJAS2020.csv"
)

features = [
    "u",
    "v",
    "q",
    "elevation",
    "dh_dx",
    "dh_dy"
]

X = df[features]
y = df["rain"]

if X.isna().any().any() or y.isna().any():
    raise ValueError("Missing values in training data")

print("Training observations:", len(df))
print("Predictors:", features)

# -------------------------------------
# 2. Define Random Forest
# -------------------------------------

model = RandomForestRegressor(
    n_estimators=100,
    max_depth=14,
    min_samples_leaf=5,
    max_features=0.8,
    random_state=42,
    n_jobs=2
)

# -------------------------------------
# 3. Train on all JJAS 2020 data
# -------------------------------------

model.fit(X, y)

# Calculate fitted rainfall
estimated = model.predict(X)

# -------------------------------------
# 4. Evaluate TRAINING performance
# -------------------------------------

r2 = r2_score(y, estimated)

rmse = np.sqrt(
    mean_squared_error(y, estimated)
)

mae = mean_absolute_error(y, estimated)

print("\nRANDOM FOREST — SIX PREDICTORS")
print("Training R2:", round(r2, 4))
print("Training RMSE:", round(rmse, 4), "mm/day")
print("Training MAE:", round(mae, 4), "mm/day")

# -------------------------------------
# 5. Save model for 2021 testing
# -------------------------------------

joblib.dump(
    {
        "model": model,
        "features": features,
        "training_year": 2020
    },
    OUT / "random_forest_6_trained_2020.joblib"
)

# Save numerical results
results = pd.DataFrame([{
    "Model": "Random Forest - 6 predictors",
    "Split": "Train 2020",
    "Samples": len(df),
    "R2": r2,
    "RMSE": rmse,
    "MAE": mae
}])

results.to_csv(
    OUT / "random_forest_6_results.csv",
    index=False
)

# -------------------------------------
# 6. Observed versus fitted rainfall
# -------------------------------------

plot_df = pd.DataFrame({
    "observed": y.to_numpy(),
    "estimated": estimated
})

# Same visualization sample size and seed
# used in the multiple linear regression plot
sample = plot_df.sample(
    n=min(5000, len(plot_df)),
    random_state=42
)

fig, ax = plt.subplots(figsize=(8, 7))

ax.scatter(
    sample["observed"],
    sample["estimated"],
    s=12,
    alpha=0.3
)

maximum = max(
    float(y.max()),
    float(np.max(estimated))
)

ax.plot(
    [0, maximum],
    [0, maximum],
    "r--",
    label="Perfect agreement"
)

ax.set_xlim(0, maximum * 1.03)
ax.set_ylim(0, maximum * 1.03)

ax.set_xlabel("Observed GPM rainfall (mm/day)")
ax.set_ylabel("Estimated rainfall (mm/day)")

ax.set_title(
    "Random Forest — Six Predictors\n"
    f"JJAS 2020 | Training R² = {r2:.3f}"
)

ax.grid(alpha=0.3)
ax.legend()

fig.savefig(
    OUT / "random_forest_6_observed_vs_fitted_2020.png",
    dpi=250,
    bbox_inches="tight"
)

plt.close(fig)

print("\nSaved model, results and figure in:", OUT)
