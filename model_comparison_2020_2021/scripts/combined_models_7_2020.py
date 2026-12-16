
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

OUT = Path.home() / "kerala_project/figures/combined_models_2020"

# Same training observations as the 6-predictor experiment
df = pd.read_csv(OUT / "training_table_JJAS2020.csv")

# Scale the derived index for numerical convenience
df["M_oro_x1000"] = df["M_oro"] * 1000

features = [
    "u", "v", "q",
    "elevation", "dh_dx", "dh_dy",
    "M_oro_x1000"
]

X = df[features]
y = df["rain"]

assert len(df) == 27450
assert np.isfinite(X.to_numpy()).all()
assert np.isfinite(y.to_numpy()).all()

models = {
    "Multiple linear 7": LinearRegression(),
    "Random forest 7": RandomForestRegressor(
        n_estimators=100,
        max_depth=14,
        min_samples_leaf=5,
        max_features=0.8,
        random_state=42,
        n_jobs=2
    )
}

results = []

for name, model in models.items():
    model.fit(X, y)

    fitted = model.predict(X)

    r2 = r2_score(y, fitted)
    rmse = np.sqrt(mean_squared_error(y, fitted))
    mae = mean_absolute_error(y, fitted)

    print("\n" + name)
    print("Training observations:", len(df))
    print("Training R2:", round(r2, 4))
    print("Training RMSE:", round(rmse, 4), "mm/day")
    print("Training MAE:", round(mae, 4), "mm/day")

    slug = name.lower().replace(" ", "_")

    joblib.dump(
        {
            "model": model,
            "features": features,
            "M_oro_scale": 1000,
            "training_year": 2020
        },
        OUT / f"{slug}_trained_2020.joblib"
    )

    results.append({
        "Model": name,
        "Period": "Train 2020",
        "R2": r2,
        "RMSE": rmse,
        "MAE": mae
    })

pd.DataFrame(results).to_csv(
    OUT / "seven_predictor_training_results.csv",
    index=False
)

print("\nSaved both seven-predictor models and results.")
