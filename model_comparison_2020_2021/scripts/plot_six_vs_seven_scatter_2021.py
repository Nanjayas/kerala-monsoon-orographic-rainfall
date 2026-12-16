
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.metrics import r2_score, mean_squared_error

BASE = Path.home() / "kerala_project"
OUT = BASE / "figures/combined_models_2021_test"

# Saved results from our previous 2021 evaluation
df = pd.read_csv(
    OUT / "six_vs_seven_2021_predictions.csv"
)

models = [
    "Multiple linear 6",
    "Multiple linear 7",
    "Random forest 6",
    "Random forest 7"
]

# Use identical observations in all four panels
assert len(df) == 27450
assert df[["rain"] + models].notna().all().all()

# Sample ONLY for plotting
sample = df.sample(n=5000, random_state=42)

# Identical axes for fair visual comparison
lower = min(0, float(df[models].min().min()))
upper = max(
    float(df["rain"].max()),
    float(df[models].max().max())
)

margin = (upper - lower) * 0.03
limits = (lower - margin, upper + margin)

fig, axes = plt.subplots(
    2, 2,
    figsize=(13, 11),
    sharex=True,
    sharey=True
)

for ax, name in zip(axes.flat, models):

    observed = df["rain"]
    predicted = df[name]

    r2 = r2_score(observed, predicted)
    rmse = np.sqrt(
        mean_squared_error(observed, predicted)
    )

    ax.scatter(
        sample["rain"],
        sample[name],
        s=12,
        alpha=0.3
    )

    # Red dashed 1:1 line
    ax.plot(
        limits,
        limits,
        "r--",
        linewidth=1.5,
        label="Perfect agreement"
    )

    ax.set_xlim(limits)
    ax.set_ylim(limits)

    ax.set_title(
        f"{name}\n"
        f"Test R² = {r2:.3f} | "
        f"RMSE = {rmse:.2f} mm/day"
    )

    ax.set_xlabel(
        "Observed GPM rainfall (mm/day)"
    )
    ax.set_ylabel(
        "Estimated rainfall (mm/day)"
    )

    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

fig.suptitle(
    "Kerala Monsoon — JJAS 2021 Independent Test\n"
    "Six versus Seven Predictors",
    fontsize=17
)

fig.tight_layout()

filename = OUT / "six_vs_seven_scatter_2021.png"

fig.savefig(
    filename,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Figure saved:", filename)
