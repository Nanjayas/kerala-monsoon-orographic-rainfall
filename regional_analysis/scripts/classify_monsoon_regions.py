
from pathlib import Path
import numpy as np
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

base = Path.home() / "kerala_project"

# 1. Load existing land mask
with xr.open_dataset(
    base / "data/common_grid/land_mask_kerala.nc"
) as ds:
    sftlf = ds["sftlf"].squeeze(drop=True).load()

# 2. Load SRTM elevation on ERA5 grid
with xr.open_dataset(
    base / "data/srtm/srtm_elevation_landonly_era5grid.nc"
) as ds:
    elevation = ds["Band1"].squeeze(drop=True).load()

sftlf, elevation = xr.align(
    sftlf, elevation, join="exact"
)

sftlf = sftlf.transpose("lat", "lon")
elevation = elevation.transpose("lat", "lon")

# Land fraction might be 0-1 or 0-100
threshold = 0.5 if float(sftlf.max()) <= 1.0 else 50.0
land = (sftlf.values > threshold)

height = elevation.values
lat = elevation.lat.values
lon = elevation.lon.values

# Region codes:
# 0 = Ocean
# 1 = Coastal
# 2 = Windward
# 3 = Leeward

regions = np.zeros(land.shape, dtype=np.int8)
ridge_lon = np.full(len(lat), np.nan)

# Preliminary coastal definition:
# Within 0.35 degrees east of the first land cell
# and below 250 m elevation.
COASTAL_WIDTH_DEG = 0.35
COASTAL_MAX_HEIGHT = 250.0

for j in range(len(lat)):

    # All land cells along this latitude row
    idx = np.where(land[j, :])[0]

    if len(idx) == 0:
        continue

    # Approximate mountain ridge:
    # highest elevation cell in this row
    ridge_col = idx[np.nanargmax(height[j, idx])]
    ridge_lon[j] = lon[ridge_col]

    westernmost_lon = lon[idx].min()

    for i in idx:

        is_coastal = (
            lon[i] <= westernmost_lon + COASTAL_WIDTH_DEG
            and height[j, i] <= COASTAL_MAX_HEIGHT
        )

        if is_coastal:
            regions[j, i] = 1

        elif lon[i] <= ridge_lon[j]:
            regions[j, i] = 2

        else:
            regions[j, i] = 3

# 3. Print region sizes
names = {
    1: "Coastal",
    2: "Windward",
    3: "Leeward"
}

print("Total land cells:", int(land.sum()))

for code, name in names.items():
    print(f"{name} cells:", int((regions == code).sum()))

assert int((regions > 0).sum()) == int(land.sum())

# 4. Save classification as NetCDF
region_da = xr.DataArray(
    regions,
    dims=("lat", "lon"),
    coords={"lat": lat, "lon": lon},
    name="region"
)

region_da.attrs["description"] = (
    "Provisional coastal/windward/leeward classification"
)
region_da.attrs["codes"] = (
    "0=ocean, 1=coastal, 2=windward, 3=leeward"
)

out_nc = (
    base / "data/derived/"
    "monsoon_regions_provisional_JJAS2020.nc"
)

region_da.to_dataset().to_netcdf(out_nc)

# 5. Plot the classification
cmap = ListedColormap([
    "#77c4d2",  # Coastal
    "#42967c",  # Windward
    "#daa867"   # Leeward
])

norm = BoundaryNorm([0.5, 1.5, 2.5, 3.5], cmap.N)

plotted = np.ma.masked_where(regions == 0, regions)

fig, ax = plt.subplots(figsize=(9, 8))

image = ax.pcolormesh(
    lon, lat, plotted,
    cmap=cmap, norm=norm,
    shading="auto"
)

cbar = fig.colorbar(
    image, ax=ax,
    ticks=[1, 2, 3],
    shrink=0.8
)
cbar.ax.set_yticklabels([
    "Coastal", "Windward", "Leeward"
])

# Show the row-wise ridge estimate
ax.plot(
    ridge_lon, lat,
    "k.", markersize=3,
    label="Estimated ridge cells"
)

ax.set_xlabel("Longitude (°E)")
ax.set_ylabel("Latitude (°N)")
ax.set_title(
    "Provisional Monsoon Regions - Kerala / Western Ghats"
)
ax.legend(loc="best")
ax.grid(alpha=0.2)

out_fig = (
    base / "figures/harmonized/"
    "monsoon_regions_provisional_JJAS2020.png"
)

out_fig.parent.mkdir(parents=True, exist_ok=True)

fig.savefig(
    out_fig, dpi=200,
    bbox_inches="tight"
)
plt.close(fig)

print("Saved region map:", out_fig)
print("Saved region mask:", out_nc)
