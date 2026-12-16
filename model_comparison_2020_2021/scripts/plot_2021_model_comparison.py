from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

# Output folder
base = Path.home() / "kerala_project"
outdir = base / "figures" / "model_comparison_2021"
outdir.mkdir(parents=True, exist_ok=True)

# Results from your independent JJAS 2021 test
df = pd.DataFrame({
    "Model": [
        "Multiple linear 6",
        "Random forest 6",
        "Multiple linear 7",
        "Random forest 7"
    ],
    "R2": [
        0.137235,
        0.256372,
        0.176715,
        0.263050
    ],
    "RMSE": [
        11.517952,
        10.693177,
        11.251333,
        10.645060
    ],
    "MAE": [
        7.290933,
        6.232068,
        6.915674,
        6.206490
    ]
})

# Save table also
df.to_csv(outdir / "jjas2021_model_comparison.csv", index=False)

# -------- Plot 1: grouped bar chart --------
x = np.arange(len(df))
width = 0.25

fig, ax = plt.subplots(figsize=(11, 6))

ax.bar(x - width, df["R2"], width, label="R²")
ax.bar(x, df["RMSE"], width, label="RMSE (mm/day)")
ax.bar(x + width, df["MAE"], width, label="MAE (mm/day)")

ax.set_xticks(x)
ax.set_xticklabels(df["Model"], rotation=15)
ax.set_ylabel("Metric value")
ax.set_title("JJAS 2021 Independent Test — Model Performance Comparison")
ax.legend()
ax.grid(alpha=0.25)

plt.tight_layout()
plt.savefig(outdir / "jjas2021_model_comparison_bars.png", dpi=200, bbox_inches="tight")
plt.close()

# -------- Plot 2: R² only --------
fig, ax = plt.subplots(figsize=(8, 5))
ax.bar(df["Model"], df["R2"])
ax.set_ylabel("R²")
ax.set_title("JJAS 2021 Independent Test — R² Comparison")
ax.grid(alpha=0.25)
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(outdir / "jjas2021_r2_comparison.png", dpi=200, bbox_inches="tight")
plt.close()

# -------- Plot 3: RMSE and MAE --------
fig, ax = plt.subplots(figsize=(9, 5))
x = np.arange(len(df))
width = 0.35

ax.bar(x - width/2, df["RMSE"], width, label="RMSE")
ax.bar(x + width/2, df["MAE"], width, label="MAE")

ax.set_xticks(x)
ax.set_xticklabels(df["Model"], rotation=15)
ax.set_ylabel("mm/day")
ax.set_title("JJAS 2021 Independent Test — Error Comparison")
ax.legend()
ax.grid(alpha=0.25)

plt.tight_layout()
plt.savefig(outdir / "jjas2021_error_comparison.png", dpi=200, bbox_inches="tight")
plt.close()

print("Saved in:", outdir)
print(df.to_string(index=False))
