
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path.home() / "kerala_project"
TRAIN = BASE / "figures/combined_models_2020"
TEST = BASE / "figures/combined_models_2021_test"
OUT = BASE / "figures/model_comparison_2021"
OUT.mkdir(parents=True, exist_ok=True)

# Read the actual saved results
six = pd.read_csv(
    TEST / "six_predictor_model_comparison.csv"
)
seven_train = pd.read_csv(
    TRAIN / "seven_predictor_training_results.csv"
)
seven_test = pd.read_csv(
    TEST / "six_vs_seven_2021_test.csv"
)

training = pd.concat([
    six.loc[six["Period"] == "Train 2020", ["Model", "R2"]],
    seven_train[["Model", "R2"]]
])

comparison = training.merge(
    seven_test[["Model", "R2", "RMSE", "MAE"]],
    on="Model",
    validate="one_to_one",
    suffixes=("_train", "_test")
)

order = [
    "Multiple linear 6",
    "Multiple linear 7",
    "Random forest 6",
    "Random forest 7"
]

comparison = comparison.set_index("Model").loc[order]

x = np.arange(len(order))
width = 0.34

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Training versus testing R2
axes[0].bar(
    x - width / 2,
    comparison["R2_train"],
    width,
    label="Train 2020"
)
axes[0].bar(
    x + width / 2,
    comparison["R2_test"],
    width,
    label="Test 2021"
)

axes[0].set_ylabel("R²")
axes[0].set_title("Training vs Independent Testing")
axes[0].legend()
axes[0].grid(axis="y", alpha=0.25)

# Independent test errors
axes[1].bar(
    x - width / 2,
    comparison["RMSE"],
    width,
    label="RMSE"
)
axes[1].bar(
    x + width / 2,
    comparison["MAE"],
    width,
    label="MAE"
)

axes[1].set_ylabel("Error (mm/day)")
axes[1].set_title("Independent Test Errors — 2021")
axes[1].legend()
axes[1].grid(axis="y", alpha=0.25)

for ax in axes:
    ax.set_xticks(x)
    ax.set_xticklabels(
        ["Linear 6", "Linear 7", "RF 6", "RF 7"]
    )

fig.suptitle(
    "Kerala Monsoon — JJAS 2020 Training and JJAS 2021 Testing",
    fontsize=15
)

fig.tight_layout()
fig.savefig(
    OUT / "train_test_comparison_2020_2021.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

print(comparison)
print("Summary figure saved.")
