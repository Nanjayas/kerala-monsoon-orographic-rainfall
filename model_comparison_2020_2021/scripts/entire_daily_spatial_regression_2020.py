
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path.home() / "kerala_project"
OUT = BASE / "figures/daily_spatial_regression_2020"
PLOTS = OUT / "daily_scatterplots"

PLOTS.mkdir(parents=True, exist_ok=True)


# ----------------------------------------
# 1. Load and prepare the datasets
# ----------------------------------------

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
        ).sortby("time")

        da = da.transpose("time", "lat", "lon")

    else:
        da = da.transpose("lat", "lon")

    return da


moist = load_field(
    "data/derived/orographic_moisture_JJAS2020.nc",
    "moist_upslope",
    daily=True
)

rain = load_field(
    "data/gpm/rain_land_jjas2020.nc",
    "rain",
    daily=True
)

land_fraction = load_field(
    "data/common_grid/land_mask_kerala.nc",
    "sftlf"
)

# Check exact matching dates and spatial grid
moist, rain, land_fraction = xr.align(
    moist, rain, land_fraction,
    join="exact"
)

dates = pd.to_datetime(moist.time.values)

if (
    len(dates) != 122
    or dates.min() != pd.Timestamp("2020-06-01")
    or dates.max() != pd.Timestamp("2020-09-30")
):
    raise ValueError("Unexpected JJAS 2020 dates")


# ----------------------------------------
# 2. Identify land cells
# ----------------------------------------

threshold = (
    0.5 if float(land_fraction.max()) <= 1
    else 50.0
)

land = land_fraction > threshold

print("Land cells:", int(land.sum()))
print("Number of days:", len(dates))


# ----------------------------------------
# 3. Daily spatial regression
# ----------------------------------------

records = []

for timestamp in dates:

    date = timestamp.strftime("%Y-%m-%d")
    compact_date = timestamp.strftime("%Y%m%d")

    # Select one daily map
    xmap = moist.sel(time=timestamp).where(land)
    ymap = rain.sel(time=timestamp).where(land)

    # Convert maps into paired 1D arrays
    x = xmap.values.flatten() * 1000
    y = ymap.values.flatten()

    valid = np.isfinite(x) & np.isfinite(y)

    x = x[valid]
    y = y[valid]

    n_cells = len(x)

    # Handle days with insufficient variation
    if (
        n_cells < 3
        or np.ptp(x) <= 1e-12
        or np.ptp(y) <= 1e-12
    ):
        records.append({
            "date": date,
            "n_cells": n_cells,
            "pearson": np.nan,
            "spearman": np.nan,
            "slope": np.nan,
            "intercept": np.nan,
            "r2": np.nan,
            "rmse_mm_day": np.nan,
            "status": "undefined"
        })
        continue

    # Linear regression
    slope, intercept = np.polyfit(x, y, 1)

    predicted = intercept + slope * x

    # Pearson correlation
    pearson = np.corrcoef(x, y)[0, 1]

    # Spearman correlation
    spearman = pd.Series(x).corr(
        pd.Series(y),
        method="spearman"
    )

    # R-squared
    sse = np.sum((y - predicted)**2)
    sst = np.sum((y - y.mean())**2)

    r2 = 1 - sse / sst

    # Root mean squared error
    rmse = np.sqrt(
        np.mean((y - predicted)**2)
    )

    records.append({
        "date": date,
        "n_cells": n_cells,
        "pearson": pearson,
        "spearman": spearman,
        "slope": slope,
        "intercept": intercept,
        "r2": r2,
        "rmse_mm_day": rmse,
        "status": "ok"
    })

    # ------------------------------------
    # 4. Scatterplot for this day
    # ------------------------------------

    fig, ax = plt.subplots(figsize=(7, 5))

    ax.scatter(
        x, y,
        s=18,
        alpha=0.55,
        label="Land grid cells"
    )

    xx = np.linspace(x.min(), x.max(), 100)

    ax.plot(
        xx,
        intercept + slope * xx,
        color="red",
        linewidth=2,
        label="Linear regression"
    )

    ax.set_xlabel("Moist-upslope index × 1000")
    ax.set_ylabel("GPM rainfall (mm/day)")

    ax.set_title(
        f"Daily spatial regression: {date}\n"
        f"Pearson={pearson:.3f}, "
        f"R²={r2:.3f}, "
        f"n={n_cells}"
    )

    ax.grid(alpha=0.3)
    ax.legend()

    fig.savefig(
        PLOTS / f"regression_{compact_date}.png",
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)


# ----------------------------------------
# 5. Save all daily statistics
# ----------------------------------------

results = pd.DataFrame(records)
results["date"] = pd.to_datetime(results["date"])
results["month"] = results["date"].dt.month

results.to_csv(
    OUT / "daily_spatial_regression_statistics.csv",
    index=False
)

print("\nDAILY REGRESSION COMPLETED")
print("Days examined:", len(results))
print("Valid regressions:",
      int((results.status == "ok").sum()))

print("\nSUMMARY OF DAILY RESULTS")
print(
    results[
        ["pearson", "spearman", "r2", "rmse_mm_day"]
    ].describe().round(4)
)


# ----------------------------------------
# 6. Monthly summary
# ----------------------------------------

monthly = results.groupby("month")[
    ["pearson", "spearman", "r2", "rmse_mm_day"]
].agg(["mean", "median"])

monthly.to_csv(
    OUT / "monthly_summary.csv"
)

print("\nMONTHLY MEDIAN STATISTICS")
print(
    results.groupby("month")[
        ["pearson", "r2", "rmse_mm_day"]
    ].median().round(4)
)


# ----------------------------------------
# 7. Daily statistics time-series figure
# ----------------------------------------

fig, axes = plt.subplots(
    3, 1,
    figsize=(12, 10),
    sharex=True,
    constrained_layout=True
)

axes[0].plot(
    results.date,
    results.pearson,
    label="Pearson"
)

axes[0].plot(
    results.date,
    results.spearman,
    label="Spearman",
    alpha=0.8
)

axes[0].axhline(0, color="black", linewidth=0.8)
axes[0].set_ylabel("Correlation")
axes[0].set_title("Daily spatial correlations")
axes[0].legend()
axes[0].grid(alpha=0.25)

axes[1].plot(
    results.date,
    results.r2
)

axes[1].set_ylabel("R²")
axes[1].set_title("Daily spatial regression R²")
axes[1].grid(alpha=0.25)

axes[2].plot(
    results.date,
    results.rmse_mm_day
)

axes[2].set_ylabel("RMSE (mm/day)")
axes[2].set_title("Daily spatial regression RMSE")
axes[2].set_xlabel("Date")
axes[2].grid(alpha=0.25)

fig.suptitle(
    "Kerala / Western Ghats — JJAS 2020\n"
    "Daily Spatial Regression: Moist-Upslope vs GPM",
    fontsize=14
)

fig.savefig(
    OUT / "daily_spatial_statistics_timeseries.png",
    dpi=200,
    bbox_inches="tight"
)

plt.close(fig)


# ----------------------------------------
# 8. Identify representative days
# ----------------------------------------

valid_results = results[
    results.status == "ok"
].copy()

if not valid_results.empty:

    highest = valid_results.loc[
        valid_results.pearson.idxmax()
    ]

    weakest = valid_results.loc[
        valid_results.pearson.abs().idxmin()
    ]

    median_value = valid_results.pearson.median()

    middle = valid_results.loc[
        (valid_results.pearson - median_value)
        .abs().idxmin()
    ]

    print("\nREPRESENTATIVE DAYS")

    for label, row in [
        ("Highest positive Pearson", highest),
        ("Closest to zero Pearson", weakest),
        ("Near median Pearson", middle)
    ]:
        print(
            label,
            "| Date:", row["date"].strftime("%Y-%m-%d"),
            "| Pearson:", round(row["pearson"], 4),
            "| R2:", round(row["r2"], 4)
        )


print("\nAll results saved in:", OUT)
print("Daily scatterplots saved in:", PLOTS)
