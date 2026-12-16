
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    r2_score,
    mean_squared_error,
    mean_absolute_error
)

BASE = Path.home() / "kerala_project"
OUT = BASE / "figures/combined_models_2020"

# Reuse the exact training observations
df = pd.read_csv(
    OUT / "training_table_JJAS2020.csv"
)

features = [
    "u", "v", "q",
    "elevation", "dh_dx", "dh_dy"
]

X = df[features]
y = df["rain"]

# Fit the six-predictor model
model = LinearRegression()
model.fit(X, y)

pred = model.predict(X)

r2 = r2_score(y, pred)
rmse = np.sqrt(mean_squared_error(y, pred))
mae = mean_absolute_error(y, pred)

print("MULTIPLE LINEAR REGRESSION — JJAS 2020")
print("Training observations:", len(df))
print("Training R2:", round(r2, 4))
print("Training RMSE:", round(rmse, 4))
print("Training MAE:", round(mae, 4))

print("\nIntercept:", model.intercept_)

print("\nCoefficients:")
for name, coefficient in zip(features, model.coef_):
    print(name, ":", coefficient)

# Save the trained model for 2021
joblib.dump(
    {
        "model": model,
        "features": features,
        "training_year": 2020
    },
    OUT / "multiple_linear_6_trained_2020.joblib"
)

print("\nSaved six-predictor model.")

