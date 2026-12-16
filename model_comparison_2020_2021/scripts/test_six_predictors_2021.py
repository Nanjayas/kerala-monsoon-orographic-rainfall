
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.metrics import (
    r2_score, mean_squared_error, mean_absolute_error
)

BASE = Path.home() / "kerala_project"
TRAIN_DIR = BASE / "figures/combined_models_2020"
OUT = BASE / "figures/combined_models_2021_test"
OUT.mkdir(parents=True, exist_ok=True)

FEATURES = ["u", "v", "q", "elevation", "dh_dx", "dh_dy"]

# ------------------------------------------
# 1. Load original 2020 training table
# ------------------------------------------

train = pd.read_csv(
    TRAIN_DIR / "training_table_JJAS2020.csv"
)

# Static terrain values and land-cell locations
static = train[
    ["lat", "lon", "elevation", "dh_dx", "dh_dy"]
].drop_duplicates(subset=["lat", "lon"]).copy()

print("2020 training observations:", len(train))
print("2020 land cells:", len(static))

if len(train) != 27450 or len(static) != 225:
    raise ValueError("Unexpected 2020 training table dimensions")

# ------------------------------------------
# 2. Load 2021 atmospheric and rain fields
# ------------------------------------------

def load_field(path, variable):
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
        raise ValueError(f"Duplicate dates in {path}")

    da = da.assign_coords(time=dates)
    return da.sortby("time").sortby("lat").sortby("lon")

files = {
    "u": (
        BASE / "data/era5/ua_700hPa_daily_JJAS2021.nc",
        "ua"
    ),
    "v": (
        BASE / "data/era5/va_700hPa_daily_JJAS2021.nc",
        "va"
    ),
    "q": (
        BASE / "data/era5/q_700hPa_daily_JJAS2021_era5grid_corrected.nc",
        "q"
    ),
    "rain": (
        BASE / "data/gpm/rain_land_jjas2021.nc",
        "rain"
    )
}

arrays = {
    name: load_field(path, variable)
    for name, (path, variable) in files.items()
}

aligned = xr.align(*arrays.values(), join="exact")
ds = xr.Dataset(dict(zip(arrays.keys(), aligned)))

expected_dates = pd.date_range(
    "2021-06-01", "2021-09-30", freq="D"
)

if not np.array_equal(ds.time.values, expected_dates.values):
    raise ValueError("2021 dates are incomplete or incorrect")

# ------------------------------------------
# 3. Use exactly the 2020 land cells
# ------------------------------------------

fields = ds.to_dataframe().reset_index()

# Match coordinate keys safely despite CSV rounding
for table in (fields, static):
    table["lat_key"] = table["lat"].round(6)
    table["lon_key"] = table["lon"].round(6)

test = fields.merge(
    static,
    on=["lat_key", "lon_key"],
    how="inner",
    validate="many_to_one",
    suffixes=("", "_2020")
)

if len(test) != 122 * 225:
    raise ValueError(
        f"Expected 27450 matched observations, got {len(test)}. "
        "Check whether the 2020 and 2021 grids match."
    )

if (
    np.max(np.abs(test["lat"] - test["lat_2020"])) > 1e-6
    or np.max(np.abs(test["lon"] - test["lon_2020"])) > 1e-6
):
    raise ValueError("Spatial coordinate difference is too large")

# Do not silently drop missing rainfall observations
if not np.isfinite(test[FEATURES + ["rain"]].to_numpy()).all():
    raise ValueError(
        "Some 2020 land cells have missing 2021 data. "
        "Check the 2021 rainfall mask and predictor fields."
    )

print("2021 test observations:", len(test))
print("2021 test days:", test.time.nunique())
print("Observations per day:", len(test) // 122)

# ------------------------------------------
# 4. Load SAVED models — NO retraining
# ------------------------------------------

model_files = {
    "Multiple linear 6":
        TRAIN_DIR / "multiple_linear_6_trained_2020.joblib",
    "Random forest 6":
        TRAIN_DIR / "random_forest_6_trained_2020.joblib"
}

def metrics(observed, estimated):
    return {
        "R2": r2_score(observed, estimated),
        "RMSE": np.sqrt(mean_squared_error(observed, estimated)),
        "MAE": mean_absolute_error(observed, estimated)
    }

results = []
predictions = test[["time", "lat", "lon", "rain"]].copy()

# A fair reference prediction based only on 2020
baseline = np.full(len(test), train["rain"].mean())
baseline_scores = metrics(test["rain"], baseline)

results.append({
    "Model": "2020 mean baseline",
    "Period": "Test 2021",
    **baseline_scores
})

for name, filename in model_files.items():

    saved = joblib.load(filename)

    if list(saved["features"]) != FEATURES:
        raise ValueError(f"Feature mismatch for {name}")

    model = saved["model"]

    # Evaluate existing model on training data
    train_pred = model.predict(train[FEATURES])
    train_scores = metrics(train["rain"], train_pred)

    # Apply existing model to completely unseen 2021
    test_pred = model.predict(test[FEATURES])
    test_scores = metrics(test["rain"], test_pred)

    print(f"\n{name}")
    print("2020 training:", train_scores)
    print("2021 testing:", test_scores)

    results.append({
        "Model": name,
        "Period": "Train 2020",
        **train_scores
    })

    results.append({
        "Model": name,
        "Period": "Test 2021",
        **test_scores
    })

    predictions[name] = test_pred

# ------------------------------------------
# 5. Save numerical results and predictions
# ------------------------------------------

pd.DataFrame(results).to_csv(
    OUT / "six_predictor_model_comparison.csv",
    index=False
)

predictions.to_csv(
    OUT / "six_predictor_predictions_2021.csv",
    index=False
)

# ------------------------------------------
# 6. Plot 2021 observed vs predicted rainfall
# ------------------------------------------

sample = predictions.sample(
    n=5000, random_state=42
)

model_names = list(model_files.keys())

lower = min(
    0,
    float(predictions[model_names].min().min())
)
upper = max(
    float(predictions["rain"].max()),
    float(predictions[model_names].max().max())
)

fig, axes = plt.subplots(
    1, 2, figsize=(13, 6), sharex=True, sharey=True
)

for ax, name in zip(axes, model_names):

    scores = metrics(
        predictions["rain"],
        predictions[name]
    )

    ax.scatter(
        sample["rain"],
        sample[name],
        s=10,
        alpha=0.25
    )

    ax.plot(
        [lower, upper], [lower, upper],
        "r--", label="Perfect agreement"
    )

    ax.set_title(
        f"{name}\n2021 Test R² = {scores['R2']:.3f}"
    )
    ax.set_xlabel("Observed GPM rainfall (mm/day)")
    ax.set_ylabel("Estimated rainfall (mm/day)")
    ax.set_xlim(lower - 2, upper * 1.03)
    ax.set_ylim(lower - 2, upper * 1.03)
    ax.grid(alpha=0.3)
    ax.legend()

fig.suptitle(
    "JJAS 2021 — Independent Test of 2020-Trained Models"
)

fig.tight_layout()
fig.savefig(
    OUT / "six_predictor_2021_test_scatter.png",
    dpi=250,
    bbox_inches="tight"
)
plt.close(fig)

print("\nResults saved in:", OUT)
print(pd.DataFrame(results).to_string(index=False))
