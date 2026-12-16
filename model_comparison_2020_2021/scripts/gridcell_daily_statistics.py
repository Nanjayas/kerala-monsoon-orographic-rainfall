
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ==========================================
# KERALA MONSOON PROJECT - JJAS 2020
# Daily grid-cell statistical analysis
# Pearson, Spearman, and linear regression
# ==========================================

base = Path.home() / "kerala_project"

output = base / "figures/gridcell_statistics_JJAS2020"
output.mkdir(parents=True, exist_ok=True)

SAVE_RMSE = True

# ------------------------------------------
# 1. LOAD DAILY DATA
# ------------------------------------------

with xr.open_dataset(
    base / "data/gpm/rain_land_jjas2020.nc"
) as ds:
    rain = ds["rain"].load()

with xr.open_dataset(
    base / "data/derived/orographic_moisture_JJAS2020.nc"
) as ds:
    moist = ds["moist_upslope"].load()

# IMPORTANT:
# Do not calculate seasonal averages here.
# We need daily data for each grid cell.

# ------------------------------------------
# 2. ALIGN DAILY CALENDAR DATES
# ------------------------------------------

rain_dates = rain.time.values.astype("datetime64[D]")
moist_dates = moist.time.values.astype("datetime64[D]")

if (
    len(rain_dates) != 122
    or len(moist_dates) != 122
    or not np.array_equal(rain_dates, moist_dates)
    or len(np.unique(rain_dates)) != 122
):
    raise ValueError("Daily calendar dates do not match!")

# Standardize daily labels to midnight.
rain = rain.assign_coords(time=rain_dates)
moist = moist.assign_coords(time=moist_dates)

# Verify matching coordinates
rain, moist = xr.align(rain, moist, join="exact")

# Standardize dimension order
rain = rain.transpose("time", "lat", "lon")
moist = moist.transpose("time", "lat", "lon")

latitudes = rain.lat.values
longitudes = rain.lon.values

print("Daily data shape:", rain.shape)

# ------------------------------------------
# 3. PREPARE EMPTY STATISTICAL MAPS
# ------------------------------------------

shape = (len(latitudes), len(longitudes))

names = [
    "pearson", "spearman", "slope",
    "intercept", "r2", "rmse"
]

maps = {
    name: np.full(shape, np.nan)
    for name in names
}

results = []

# ------------------------------------------
# 4. LOOP OVER ALL GRID CELLS
# ------------------------------------------

for j, lat in enumerate(latitudes):
    for i, lon in enumerate(longitudes):

        # 122 daily observations at one location
        x_all = moist.values[:, j, i] * 1000
        y_all = rain.values[:, j, i]

        # Retain days with both measurements
        valid = np.isfinite(x_all) & np.isfinite(y_all)

        # Skip ocean cells
        if not valid.any():
            continue

        x = x_all[valid]
        y = y_all[valid]

        n = len(x)

        # Initialize undefined statistics as NaN
        stats = {
            name: np.nan
            for name in names
        }

        # Need sufficient observations and variation
        if (
            n >= 30
            and np.ptp(x) > 1e-12
            and np.ptp(y) > 1e-12
        ):

            # A. PEARSON CORRELATION
            stats["pearson"] = np.corrcoef(x, y)[0, 1]

            # B. SPEARMAN CORRELATION
            stats["spearman"] = pd.Series(x).corr(
                pd.Series(y),
                method="spearman"
            )

            # C. SIMPLE LINEAR REGRESSION
            slope, intercept = np.polyfit(x, y, 1)

            predicted = intercept + slope * x

            # D. R-SQUARED
            sse = np.sum((y - predicted) ** 2)
            sst = np.sum((y - y.mean()) ** 2)

            r2 = 1 - sse / sst

            # E. RMSE
            rmse = np.sqrt(
                np.mean((y - predicted) ** 2)
            )

            stats.update({
                "slope": slope,
                "intercept": intercept,
                "r2": r2,
                "rmse": rmse
            })

        # Store statistics in their geographical cells
        for name in names:
            maps[name][j, i] = stats[name]

        # Store numerical results for CSV
        results.append({
            "lat": float(lat),
            "lon": float(lon),
            "n_days": n,
            **stats
        })

# ------------------------------------------
# 5. SAVE NUMERICAL RESULTS
# ------------------------------------------

df = pd.DataFrame(results)

csv_path = output / "gridcell_statistics.csv"
df.to_csv(csv_path, index=False)

print("\nNumber of land cells:", len(df))
print("Valid regressions:", df["r2"].notna().sum())
print("CSV saved:", csv_path)

# ------------------------------------------
# 6. FUNCTION FOR SEPARATE MAPS
# ------------------------------------------

def save_map(field, title, filename, label,
             cmap="viridis", vmin=None, vmax=None):

    fig, ax = plt.subplots(figsize=(8, 6))

    image = ax.pcolormesh(
        longitudes,
        latitudes,
        field,
        shading="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax
    )

    fig.colorbar(image, ax=ax, label=label)

    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title(title)

    ax.set_aspect("equal", adjustable="box")

    fig.savefig(
        output / filename,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Saved:", filename)

# ------------------------------------------
# 7. PEARSON MAP
# ------------------------------------------

save_map(
    maps["pearson"],
    "Daily Pearson Correlation - JJAS 2020",
    "pearson_map.png",
    "Pearson r",
    cmap="RdBu_r",
    vmin=-1,
    vmax=1
)

# ------------------------------------------
# 8. SPEARMAN MAP
# ------------------------------------------

save_map(
    maps["spearman"],
    "Daily Spearman Correlation - JJAS 2020",
    "spearman_map.png",
    "Spearman rho",
    cmap="RdBu_r",
    vmin=-1,
    vmax=1
)

# ------------------------------------------
# 9. REGRESSION SLOPE MAP
# ------------------------------------------

# Use a symmetric color scale around zero
finite_slopes = maps["slope"][np.isfinite(maps["slope"])]

if len(finite_slopes) > 0:
    slope_limit = max(
        float(np.percentile(np.abs(finite_slopes), 98)),
        1e-9
    )

    save_map(
        maps["slope"],
        "Daily Regression Slope - JJAS 2020",
        "regression_slope_map.png",
        "Slope (mm/day per 0.001 m/s index)",
        cmap="RdBu_r",
        vmin=-slope_limit,
        vmax=slope_limit
    )

# ------------------------------------------
# 10. REGRESSION R-SQUARED MAP
# ------------------------------------------

save_map(
    maps["r2"],
    "Daily Regression R-squared - JJAS 2020",
    "regression_r2_map.png",
    "R² (in-sample)",
    cmap="viridis",
    vmin=0,
    vmax=1
)

# ------------------------------------------
# 11. OPTIONAL RMSE MAP
# ------------------------------------------

if SAVE_RMSE:
    save_map(
        maps["rmse"],
        "Daily Regression RMSE - JJAS 2020",
        "regression_rmse_map.png",
        "RMSE (mm/day)"
    )

# ------------------------------------------
# 12. SCATTERPLOTS FOR EXAMPLE CELLS
# ------------------------------------------

# Select:
# 1. Cell with highest Pearson r
# 2. Cell closest to median Pearson r
# 3. Cell with Pearson r closest to zero

scatter_dir = output / "example_scatterplots"
scatter_dir.mkdir(exist_ok=True)

valid_df = df.dropna(subset=["pearson"]).copy()

if not valid_df.empty:

    median_r = valid_df["pearson"].median()

    candidates = [
        (
            "highest_pearson",
            valid_df["pearson"].idxmax()
        ),
        (
            "median_pearson",
            (valid_df["pearson"] - median_r).abs().idxmin()
        ),
        (
            "closest_to_zero",
            valid_df["pearson"].abs().idxmin()
        )
    ]

    used = set()

    for label, index in candidates:

        # Avoid producing duplicate cell plots
        if index in used:
            continue

        used.add(index)

        row = df.loc[index]

        # Retrieve the selected grid cell
        j = int(np.argmin(np.abs(latitudes - row["lat"])))
        i = int(np.argmin(np.abs(longitudes - row["lon"])))

        x = moist.values[:, j, i] * 1000
        y = rain.values[:, j, i]

        valid = np.isfinite(x) & np.isfinite(y)

        x = x[valid]
        y = y[valid]

        predicted = row["intercept"] + row["slope"] * x

        order = np.argsort(x)

        fig, ax = plt.subplots(figsize=(7, 5))

        ax.scatter(
            x, y,
            alpha=0.65,
            s=25,
            label="Daily observations"
        )

        ax.plot(
            x[order],
            predicted[order],
            color="red",
            linewidth=2,
            label="Linear regression"
        )

        ax.set_xlabel(
            "Daily moist-upslope index × 1000"
        )
        ax.set_ylabel("Daily rainfall (mm/day)")

        ax.set_title(
            f"{label.replace('_', ' ').title()}\n"
            f"Lat {row['lat']:.3f}, "
            f"Lon {row['lon']:.3f}\n"
            f"Pearson={row['pearson']:.3f}, "
            f"Spearman={row['spearman']:.3f}, "
            f"R²={row['r2']:.3f}"
        )

        ax.legend()
        ax.grid(alpha=0.3)

        fig.savefig(
            scatter_dir / f"{label}.png",
            dpi=200,
            bbox_inches="tight"
        )

        plt.close(fig)

        print("Saved example scatterplot:", label)

print("\nALL ANALYSES COMPLETED!")
print("Output folder:", output)
