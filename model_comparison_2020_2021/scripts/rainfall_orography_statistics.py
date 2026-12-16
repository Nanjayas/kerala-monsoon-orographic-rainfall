from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

base = Path.home() / "kerala_project"

# 1. Load JJAS 2020 GPM rainfall
with xr.open_dataset(
    base / "data/gpm/rain_land_jjas2020.nc"
) as ds:
    rain = ds["rain"].sum("time", skipna=False).load()

# 2. Load calculated orographic diagnostics
with xr.open_dataset(
    base / "data/derived/orographic_moisture_JJAS2020.nc"
) as ds:
    w_oro = ds["w_oro"].mean("time").load()
    moist = ds["moist_upslope"].mean("time").load()

# 3. Verify matching spatial coordinates
rain, w_oro, moist = xr.align(
    rain, w_oro, moist, join="exact"
)

# 4. Select valid land cells
valid = (
    np.isfinite(rain.values)
    & np.isfinite(w_oro.values)
    & np.isfinite(moist.values)
)

data = pd.DataFrame({
    "rainfall": rain.values[valid],
    "w_oro": w_oro.values[valid],
    "moist_upslope": moist.values[valid],
})

# 5. Pearson and Spearman correlations
print("Number of land cells:", len(data))

print("\nPearson correlation:")
print(data.corr(method="pearson"))

print("\nSpearman correlation:")
print(data.corr(method="spearman"))

# 6. Simple linear regression
X = data["moist_upslope"].to_numpy() * 1000
Y = data["rainfall"].to_numpy()

slope, intercept = np.polyfit(X, Y, 1)

Y_pred = intercept + slope * X

# 7. Regression evaluation
r2 = 1 - np.sum((Y - Y_pred)**2) / np.sum(
    (Y - Y.mean())**2
)

rmse = np.sqrt(np.mean((Y - Y_pred)**2))

print("\nLinear regression results:")
print("Intercept:", intercept, "mm")
print("Slope:", slope)
print("R-squared:", r2)
print("RMSE:", rmse, "mm")
