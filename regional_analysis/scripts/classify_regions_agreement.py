
from pathlib import Path
import numpy as np
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

base = Path.home() / "kerala_project"

# Load our ORIGINAL regional classification
with xr.open_dataset(
    base / "data/derived/monsoon_regions_provisional_JJAS2020.nc"
) as ds:
    original = ds["region"].load()

# Load SRTM elevation
with xr.open_dataset(
    base / "data/srtm/srtm_elevation_landonly_era5grid.nc"
) as ds:
    elevation = ds["Band1"].squeeze(drop=True).load()

original, elevation = xr.align(
    original, elevation, join="exact"
)

original = original.transpose("lat", "lon")
elevation = elevation.transpose("lat", "lon")

lat = original.lat.values
lon = original.lon.values
height = elevation.values

# Copy the original classification
new_regions = original.values.copy()

# Mark cells where the two ridge methods
# give different windward/leeward classifications
uncertain = np.zeros(original.shape, dtype=bool)

for j in range(len(lat)):

    land_idx = np.where(
        (original.values[j, :] > 0)
        & np.isfinite(height[j, :])
    )[0]

    if len(land_idx) == 0:
        continue

    westernmost = lon[land_idx].min()

    # Teammate's ridge search method
    candidates = land_idx[
        lon[land_idx] <= westernmost + 1.5
    ]

    ridge_col = candidates[
        np.argmax(height[j, candidates])
    ]

    restricted_ridge_lon = lon[ridge_col]

    for i in land_idx:

        # Preserve existing coastal classification
        if original.values[j, i] == 1:
            restricted_region = 1

        elif lon[i] <= restricted_ridge_lon:
            restricted_region = 2

        else:
            restricted_region = 3

        # Exclude only cells with conflicting labels
        if restricted_region != original.values[j, i]:
            new_regions[j, i] = 4
            uncertain[j, i] = True

# Print classification results
names = {
    1: "Coastal",
    2: "Windward",
    3: "Leeward",
    4: "Uncertain"
}

print("\nREVISED REGIONAL CLASSIFICATION")

for code, name in names.items():
    print(
        name,
        "cells:",
        int(np.sum(new_regions == code))
    )

print(
    "Total land cells:",
    int(np.sum(new_regions > 0))
)

affected_rows = np.unique(
    lat[np.where(uncertain)[0]]
)

print("Affected latitude rows:", affected_rows)
print("Uncertain cells:", int(uncertain.sum()))

assert np.sum(new_regions > 0) == 225

# Save new classification
region_da = xr.DataArray(
    new_regions,
    dims=("lat", "lon"),
    coords={"lat": lat, "lon": lon},
    name="region"
)

region_da.attrs["codes"] = (
    "0=ocean, 1=coastal, 2=windward, "
    "3=leeward, 4=uncertain"
)
region_da.attrs["status"] = (
    "Provisional; disagreement cells excluded"
)

out_nc = (
    base / "data/derived/"
    "monsoon_regions_agreement_JJAS2020.nc"
)

region_da.to_dataset().to_netcdf(out_nc)

# Plot
cmap = ListedColormap([
    "#77c4d2",
    "#42967c",
    "#daa867",
    "#999999"
])

norm = BoundaryNorm(
    [0.5, 1.5, 2.5, 3.5, 4.5],
    cmap.N
)

fig, ax = plt.subplots(figsize=(9, 8))

im = ax.pcolormesh(
    lon, lat,
    np.ma.masked_where(new_regions == 0, new_regions),
    cmap=cmap,
    norm=norm,
    shading="auto"
)

cbar = fig.colorbar(
    im,
    ax=ax,
    ticks=[1, 2, 3, 4]
)

cbar.ax.set_yticklabels([
    "Coastal",
    "Windward",
    "Leeward",
    "Uncertain"
])

ax.set_xlabel("Longitude (°E)")
ax.set_ylabel("Latitude (°N)")
ax.set_title(
    "Kerala Monsoon Regions\n"
    "Ridge-Disagreement Cells Excluded"
)

out_fig = (
    base / "figures/harmonized/"
    "monsoon_regions_agreement_JJAS2020.png"
)

fig.savefig(out_fig, dpi=200, bbox_inches="tight")
plt.close(fig)

print("\nSaved mask:", out_nc)
print("Saved map:", out_fig)
