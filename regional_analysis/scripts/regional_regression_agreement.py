
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

base = Path.home() / "kerala_project"

out = base / "figures/regional_regression_agreement"
out.mkdir(parents=True, exist_ok=True)

# 1. Load daily GPM rainfall
with xr.open_dataset(
    base / "data/gpm/rain_land_jjas2020.nc"
) as ds:
    rain = ds["rain"].load()

# 2. Load daily moist-upslope index
with xr.open_dataset(
    base / "data/derived/orographic_moisture_JJAS2020.nc"
) as ds:
    moist = ds["moist_upslope"].load()

# 3. Load NEW region classification
with xr.open_dataset(
    base / "data/derived/monsoon_regions_agreement_JJAS2020.nc"
) as ds:
    regions = ds["region"].load()

# 4. Verify matching daily dates
rain_dates = rain.time.values.astype("datetime64[D]")
moist_dates = moist.time.values.astype("datetime64[D]")

if (
    len(rain_dates) != 122
    or not np.array_equal(rain_dates, moist_dates)
    or len(np.unique(rain_dates)) != 122
):
    raise ValueError("Daily dates do not match!")

rain = rain.assign_coords(time=rain_dates)
moist = moist.assign_coords(time=moist_dates)

rain, moist, regions = xr.align(
    rain, moist, regions, join="exact"
)

# Only codes 1, 2, 3 are analysed.
# Code 4 (uncertain) is excluded.
names = {
    1: "Coastal",
    2: "Windward",
    3: "Leeward"
}

results = []

for code, name in names.items():

    mask = regions == code
    n_cells = int(mask.sum())

    # Average over space separately for each day
    daily_rain = rain.where(mask).mean(
        dim=["lat", "lon"]
    )

    daily_moist = moist.where(mask).mean(
        dim=["lat", "lon"]
    )

    x_all = daily_moist.values * 1000
    y_all = daily_rain.values

    valid = (
        np.isfinite(x_all)
        & np.isfinite(y_all)
    )

    x = x_all[valid]
    y = y_all[valid]

    if (
        len(x) < 30
        or np.ptp(x) <= 1e-12
        or np.ptp(y) <= 1e-12
    ):
        print(name, ": regression undefined")
        continue

    # Pearson and Spearman
    pearson = np.corrcoef(x, y)[0, 1]

    spearman = pd.Series(x).corr(
        pd.Series(y), method="spearman"
    )

    # Ordinary least squares regression
    slope, intercept = np.polyfit(x, y, 1)

    predicted = intercept + slope * x

    r2 = 1 - (
        np.sum((y - predicted)**2)
        / np.sum((y - y.mean())**2)
    )

    rmse = np.sqrt(
        np.mean((y - predicted)**2)
    )

    results.append({
        "Region": name,
        "Cells": n_cells,
        "Days": len(x),
        "Pearson": pearson,
        "Spearman": spearman,
        "Slope": slope,
        "Intercept": intercept,
        "R2": r2,
        "RMSE": rmse
    })

    # Create separate regression plot
    fig, ax = plt.subplots(figsize=(8, 6))

    ax.scatter(
        x, y,
        alpha=0.6,
        label="Daily regional observations"
    )

    xline = np.linspace(x.min(), x.max(), 100)
    yline = intercept + slope * xline

    ax.plot(
        xline, yline,
        color="red",
        linewidth=2,
        label="Linear regression"
    )

    ax.set_xlabel("Mean moist-upslope index x 1000")
    ax.set_ylabel("Mean GPM rainfall (mm/day)")

    ax.set_title(
        f"{name} - JJAS 2020\n"
        f"Pearson={pearson:.3f}, "
        f"Spearman={spearman:.3f}, "
        f"R2={r2:.3f}"
    )

    ax.legend()
    ax.grid(alpha=0.3)

    fig.savefig(
        out / f"{name.lower()}_regression.png",
        dpi=200,
        bbox_inches="tight"
    )
    plt.close(fig)

# Save and print comparison
df = pd.DataFrame(results)

df.to_csv(
    out / "regional_comparison.csv",
    index=False
)

print("\nREGIONAL REGRESSION COMPARISON")
print(df.round(4).to_string(index=False))
print("\nSaved results:", out)
