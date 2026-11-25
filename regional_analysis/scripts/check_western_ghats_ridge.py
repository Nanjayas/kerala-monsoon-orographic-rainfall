
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

base = Path.home() / "kerala_project"
out = base / "figures/harmonized"
out.mkdir(parents=True, exist_ok=True)

# Load SRTM elevation
with xr.open_dataset(
    base / "data/srtm/srtm_elevation_landonly_era5grid.nc"
) as ds:
    h = ds["Band1"].squeeze(drop=True).load()

# Load the actual ERA5 land-fraction mask
with xr.open_dataset(
    base / "data/common_grid/land_mask_kerala.nc"
) as ds:
    fraction = ds["sftlf"].squeeze(drop=True).load()

h, fraction = xr.align(h, fraction, join="exact")

h = h.transpose("lat", "lon").sortby("lat")
fraction = fraction.transpose("lat", "lon").sortby("lat")

threshold = 0.5 if float(fraction.max()) <= 1 else 50.0
land = fraction.values > threshold

height = np.where(land, h.values, np.nan)
lat = h.lat.values
lon = h.lon.values

ridge_original = np.full(len(lat), np.nan)
ridge_restricted = np.full(len(lat), np.nan)

records = []

for j in range(len(lat)):

    # Valid land cells with elevation
    idx = np.where(
        land[j] & np.isfinite(height[j])
    )[0]

    if len(idx) == 0:
        continue

    west = lon[idx].min()

    # Method 1: Highest cell anywhere in this row
    global_col = idx[np.argmax(height[j, idx])]

    # Method 2: Highest cell within 1.5 degrees
    near = idx[lon[idx] <= west + 1.5]

    if len(near) == 0:
        continue

    restricted_col = near[np.argmax(height[j, near])]

    ridge_original[j] = lon[global_col]
    ridge_restricted[j] = lon[restricted_col]

    records.append({
        "lat": float(lat[j]),
        "original_ridge_lon": float(lon[global_col]),
        "restricted_ridge_lon": float(lon[restricted_col]),
        "original_height_m": float(
            height[j, global_col]
        ),
        "restricted_height_m": float(
            height[j, restricted_col]
        ),
        "different_cell": bool(
            global_col != restricted_col
        )
    })

# Save numerical comparison
df = pd.DataFrame(records)

csv_file = out / "ridge_method_comparison.csv"
df.to_csv(csv_file, index=False)

print("Land cells:", int(land.sum()))
print("Latitude rows evaluated:", len(df))
print(
    "Rows with different ridge cells:",
    int(df["different_cell"].sum())
)

print("\nRows where the methods differ:")
print(
    df.loc[df["different_cell"]].round(3).to_string(
        index=False
    )
)

# Plot SRTM elevation and both ridge methods
fig, ax = plt.subplots(figsize=(10, 8))

im = ax.pcolormesh(
    lon, lat,
    np.ma.masked_invalid(height),
    shading="auto",
    cmap="terrain"
)

fig.colorbar(
    im, ax=ax, label="SRTM elevation (m)"
)

# Overlay approximate elevation contours
ax.contour(
    lon, lat, height,
    levels=[500, 1000],
    colors="black",
    linewidths=0.5,
    alpha=0.5
)

# Original method
ax.scatter(
    ridge_original,
    lat,
    color="black",
    marker="o",
    s=25,
    label="Highest cell in full row"
)

# Teammate's proposed method
ax.scatter(
    ridge_restricted,
    lat,
    color="red",
    marker="x",
    s=45,
    label="Highest cell within coastal 1.5°"
)

ax.set_xlabel("Longitude (°E)")
ax.set_ylabel("Latitude (°N)")
ax.set_title(
    "Western Ghats Ridge Candidates\n"
    "SRTM elevation and comparison of methods"
)

ax.legend()
ax.grid(alpha=0.2)

figure = out / "ridge_method_comparison.png"

fig.savefig(
    figure,
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)

print("\nSaved map:", figure)
print("Saved table:", csv_file)
