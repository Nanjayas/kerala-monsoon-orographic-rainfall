
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    r2_score,
    mean_squared_error,
    mean_absolute_error
)
import joblib

BASE = Path.home() / "kerala_project"
OUT = BASE / "figures/combined_models_2020"
OUT.mkdir(parents=True, exist_ok=True)


# 1. Load and align the existing data
def load_field(path, variable, daily=False):
    with xr.open_dataset(BASE / path) as ds:
        da = ds[variable].squeeze(drop=True).load()

    rename = {}
    if "latitude" in da.dims:
        rename["latitude"] = "lat"
    if "longitude" in da.dims:
        rename["longitude"] = "lon"

    if rename:
        da = da.rename(rename)

    da = da.sortby("lat").sortby("lon")

    if daily:
        dates = pd.to_datetime(
            da.time.values
        ).normalize()

        if len(np.unique(dates)) != len(dates):
            raise ValueError("Duplicate daily dates")

        da = da.assign_coords(
            time=dates.values
        ).transpose("time", "lat", "lon")
    else:
        da = da.transpose("lat", "lon")

    return da


u = load_field(
    "data/era5/ua_700hPa_daily_JJAS2020_landonly.nc",
    "ua", True
)

v = load_field(
    "data/era5/va_700hPa_daily_JJAS2020_landonly.nc",
    "va", True
)

q = load_field(
    "data/era5/q_700hPa_daily_JJAS2020_landonly.nc",
    "q", True
)

rain = load_field(
    "data/gpm/rain_land_jjas2020.nc",
    "rain", True
)

h = load_field(
    "data/srtm/srtm_elevation_landonly_era5grid.nc",
    "Band1"
)

dx = load_field(
    "data/srtm/srtm_gradients_landonly_era5grid.nc",
    "dh_dx"
)

dy = load_field(
    "data/srtm/srtm_gradients_landonly_era5grid.nc",
    "dh_dy"
)

land_fraction = load_field(
    "data/common_grid/land_mask_kerala.nc",
    "sftlf"
)

u, v, q, rain, h, dx, dy, land_fraction = xr.align(
    u, v, q, rain, h, dx, dy, land_fraction,
    join="exact"
)

dates = pd.to_datetime(u.time.values)

if (
    len(dates) != 122
    or dates.min() != pd.Timestamp("2020-06-01")
    or dates.max() != pd.Timestamp("2020-09-30")
):
    raise ValueError("Unexpected 2020 time coverage")


# 2. Define land cells
threshold = (
    0.5 if float(land_fraction.max()) <= 1
    else 50.0
)

land = land_fraction > threshold


# 3. Calculate moist-upslope index
w_oro = u * dx + v * dy
M = q * w_oro.clip(min=0)


# 4. Combine spatial and temporal observations
data = xr.Dataset({
    "u": u,
    "v": v,
    "q": q,
    "elevation": h,
    "dh_dx": dx,
    "dh_dy": dy,
    "M_oro": M,
    "rain": rain
}).where(land)

df = data.to_dataframe().reset_index()

features_all = [
    "u", "v", "q",
    "elevation", "dh_dx", "dh_dy", "M_oro"
]

df = df.replace([np.inf, -np.inf], np.nan)
df = df.dropna(subset=features_all + ["rain"])

print("Land cells:", int(land.sum()))
print("Days:", df["time"].nunique())
print("Valid observations:", len(df))

if df["time"].nunique() != 122:
    raise ValueError("Some dates have no valid observations")

# Save shared dataset for later models
df.to_csv(
    OUT / "training_table_JJAS2020.csv",
    index=False
)


# 5. Fit ONE simple linear regression on all of 2020
# Scale M for numerical readability
X = df[["M_oro"]].values * 1000
y = df["rain"].values

model = LinearRegression()
model.fit(X, y)

pred = model.predict(X)

r2 = r2_score(y, pred)
rmse = np.sqrt(mean_squared_error(y, pred))
mae = mean_absolute_error(y, pred)

pearson = np.corrcoef(X[:, 0], y)[0, 1]

print("\nCOMBINED LINEAR REGRESSION — JJAS 2020")
print("Slope:", model.coef_[0])
print("Intercept:", model.intercept_)
print("Pearson:", pearson)
print("Training R2:", r2)
print("Training RMSE:", rmse, "mm/day")
print("Training MAE:", mae, "mm/day")


# 6. Save fitted model for 2021
joblib.dump(
    {
        "model": model,
        "feature": "M_oro",
        "scale": 1000,
        "training_year": 2020
    },
    OUT / "linear_M_trained_2020.joblib"
)


# 7. Plot observed vs M with fitted line
sample = df.sample(
    n=min(5000, len(df)),
    random_state=42
)

fig, ax = plt.subplots(figsize=(8, 6))

ax.scatter(
    sample["M_oro"] * 1000,
    sample["rain"],
    s=10,
    alpha=0.25
)

xx = np.linspace(X.min(), X.max(), 200)
yy = model.predict(xx.reshape(-1, 1))

ax.plot(
    xx, yy,
    color="red",
    linewidth=2,
    label="Fitted regression"
)

ax.set_xlabel("Moist-upslope index × 1000")
ax.set_ylabel("GPM rainfall (mm/day)")

ax.set_title(
    "Combined Spatial-Temporal Regression\n"
    f"JJAS 2020 | Training R² = {r2:.3f}"
)

ax.grid(alpha=0.3)
ax.legend()

fig.savefig(
    OUT / "combined_linear_M_2020.png",
    dpi=200,
    bbox_inches="tight"
)

plt.close(fig)

print("\nFiles saved in:", OUT)
