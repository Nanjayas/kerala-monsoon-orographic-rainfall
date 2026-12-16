
from pathlib import Path
import pandas as pd

base = Path.home() / "kerala_project"

# Load our new grid-cell daily statistics
file = (
    base
    / "figures/gridcell_statistics_JJAS2020"
    / "gridcell_statistics.csv"
)

df = pd.read_csv(file)

# Our previous seasonal spatial results
previous = {
    "Pearson": 0.6637,
    "Spearman": 0.7262,
    "R2": 0.4405621699872241
}

# Mean of daily statistics across valid grid cells
daily_mean = df[
    ["pearson", "spearman", "r2"]
].mean()

# Median across grid cells
daily_median = df[
    ["pearson", "spearman", "r2"]
].median()

print("\n=== PREVIOUS SEASONAL SPATIAL ANALYSIS ===")
print("Pearson:", previous["Pearson"])
print("Spearman:", previous["Spearman"])
print("R-squared:", previous["R2"])

print("\n=== NEW DAILY GRID-CELL ANALYSIS ===")
print("Mean Pearson:", daily_mean["pearson"])
print("Mean Spearman:", daily_mean["spearman"])
print("Mean R-squared:", daily_mean["r2"])

print("\n=== MEDIAN DAILY GRID-CELL RESULTS ===")
print("Median Pearson:", daily_median["pearson"])
print("Median Spearman:", daily_median["spearman"])
print("Median R-squared:", daily_median["r2"])

print("\n=== SPATIAL VARIATION ===")

for name in ["pearson", "spearman", "r2"]:
    values = df[name].dropna()

    print(f"\n{name.upper()}")
    print("Valid grid cells:", len(values))
    print("Minimum:", values.min())
    print("Maximum:", values.max())
    print("25th percentile:", values.quantile(0.25))
    print("75th percentile:", values.quantile(0.75))

# Save a compact comparison table
comparison = pd.DataFrame({
    "Statistic": ["Pearson", "Spearman", "R2"],
    "Previous_spatial": [
        previous["Pearson"],
        previous["Spearman"],
        previous["R2"]
    ],
    "Mean_daily_gridcell": [
        daily_mean["pearson"],
        daily_mean["spearman"],
        daily_mean["r2"]
    ],
    "Median_daily_gridcell": [
        daily_median["pearson"],
        daily_median["spearman"],
        daily_median["r2"]
    ]
})

output = (
    base
    / "figures/gridcell_statistics_JJAS2020"
    / "spatial_temporal_comparison.csv"
)

comparison.to_csv(output, index=False)

print("\n=== COMPARISON TABLE ===")
print(comparison.to_string(index=False))

print("\nSaved:", output)
