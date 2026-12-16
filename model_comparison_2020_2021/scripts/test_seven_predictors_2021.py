
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import joblib

from sklearn.metrics import (
    r2_score, mean_squared_error, mean_absolute_error
)

BASE = Path.home() / "kerala_project"
TRAIN = BASE / "figures/combined_models_2020"
OUT = BASE / "figures/combined_models_2021_test"

# 1. Reuse EXACTLY the six-predictor test observations
test = pd.read_csv(
    OUT / "six_predictor_predictions_2021.csv",
    parse_dates=["time"]
)
test["time"] = test["time"].dt.normalize()

if len(test) != 27450 or test["time"].nunique() != 122:
    raise ValueError("Unexpected 2021 test observations")

# 2. Reuse original static terrain and land locations
train = pd.read_csv(TRAIN / "training_table_JJAS2020.csv")

static = train[
    ["lat", "lon", "elevation", "dh_dx", "dh_dy"]
].drop_duplicates(["lat", "lon"]).copy()

if len(static) != 225:
    raise ValueError("Expected 225 training land cells")

# 3. Load daily atmospheric predictors for 2021
def load(path, variable):
    with xr.open_dataset(path) as ds:
        da = ds[variable].squeeze(drop=True).load()

    renames = {
        old: new for old, new in {
            "latitude": "lat",
            "longitude": "lon",
            "valid_time": "time"
        }.items() if old in da.dims
    }

    da = da.rename(renames)

    dates = pd.to_datetime(da.time.values).normalize()

    if len(dates.unique()) != len(dates):
        raise ValueError("Duplicate atmospheric dates")

    da = da.assign_coords(time=dates)
    return da.sortby("time").sortby("lat").sortby("lon")

u = load(
    BASE / "data/era5/ua_700hPa_daily_JJAS2021.nc", "ua"
)
v = load(
    BASE / "data/era5/va_700hPa_daily_JJAS2021.nc", "va"
)
q = load(
    BASE / "data/era5/q_700hPa_daily_JJAS2021_era5grid_corrected.nc",
    "q"
)

u, v, q = xr.align(u, v, q, join="exact")

atmos = xr.Dataset({
    "u": u,
    "v": v,
    "q": q
}).to_dataframe().reset_index()

# 4. Match coordinates without changing observations
for frame in (test, static, atmos):
    frame["lat_key"] = frame["lat"].round(6)
    frame["lon_key"] = frame["lon"].round(6)

test = test.merge(
    atmos[["time", "lat_key", "lon_key", "u", "v", "q"]],
    on=["time", "lat_key", "lon_key"],
    how="left",
    validate="one_to_one"
)

test = test.merge(
    static[["lat_key", "lon_key",
            "elevation", "dh_dx", "dh_dy"]],
    on=["lat_key", "lon_key"],
    how="left",
    validate="many_to_one"
)

# 5. Compute the seventh predictor
w_oro = test["u"] * test["dh_dx"] + test["v"] * test["dh_dy"]

test["M_oro_x1000"] = (
    1000 * test["q"] * np.maximum(w_oro, 0)
)

features = [
    "u", "v", "q",
    "elevation", "dh_dx", "dh_dy",
    "M_oro_x1000"
]

if len(test) != 27450:
    raise ValueError("Test observation count changed")

if not np.isfinite(test[features + ["rain"]].to_numpy()).all():
    raise ValueError("Missing or invalid test data")

print("2021 observations:", len(test))
print("2021 days:", test["time"].nunique())
print("Predictors:", features)

# 6. Compute results for both original six-predictor models
def evaluate(observed, estimated):
    return {
        "R2": r2_score(observed, estimated),
        "RMSE": np.sqrt(mean_squared_error(observed, estimated)),
        "MAE": mean_absolute_error(observed, estimated)
    }

results = []

for name in ["Multiple linear 6", "Random forest 6"]:
    results.append({
        "Model": name,
        **evaluate(test["rain"], test[name])
    })

# 7. Load the SAVED seven-predictor models
model_files = {
    "Multiple linear 7": "multiple_linear_7_trained_2020.joblib",
    "Random forest 7": "random_forest_7_trained_2020.joblib"
}

for name, filename in model_files.items():
    saved = joblib.load(TRAIN / filename)

    if list(saved["features"]) != features:
        raise ValueError(f"Feature mismatch: {name}")

    # No model.fit() here!
    predicted = saved["model"].predict(test[features])

    test[name] = predicted

    scores = evaluate(test["rain"], predicted)
    results.append({"Model": name, **scores})

# 8. Save fair 2021 comparison
comparison = pd.DataFrame(results)

comparison.to_csv(
    OUT / "six_vs_seven_2021_test.csv",
    index=False
)

test[
    ["time", "lat", "lon", "rain",
     "Multiple linear 6", "Multiple linear 7",
     "Random forest 6", "Random forest 7"]
].to_csv(
    OUT / "six_vs_seven_2021_predictions.csv",
    index=False
)

print("\nINDEPENDENT JJAS 2021 COMPARISON")
print(comparison.to_string(index=False))
