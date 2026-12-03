cat > README.md <<'EOF'
# Full-grid random forest: daily rainfall, JJAS 2020 (6 inputs)

This step tests whether models with several physical inputs can explain **daily rainfall at every land grid cell** over Kerala and the Western Ghats.
It compares three models of increasing flexibility:

1. mean baseline,
2. multiple linear regression,
3. random forest.

The earlier regressions used the moist-upslope index M_oro as their only predictor. This step deliberately leaves M_oro out.
The next step adds it as a 7th input, so that the two runs differ in exactly one thing.

## 1. Data

All fields are on the common 25 × 25 ERA5 grid (about 30 km), for 1 June – 30 September 2020 (122 days).

| Variable | Description | Unit | File |
|---|---|---|---|
| `rain` (target) | GPM IMERG daily rainfall, land only | mm/day | `mine/landmasking/rain_land_jjas2020.nc` |
| `u`, `v` | ERA5 wind components at 700 hPa, daily | m/s | `her/kerala_project/data/era5/ua_…`, `va_700hPa_daily_JJAS2020_landonly.nc` |
| `q` | ERA5 specific humidity at 700 hPa, daily | kg/kg | `her/kerala_project/data/era5/q_700hPa_daily_JJAS2020_landonly.nc` |
| `elevation` | SRTM elevation, grid-cell mean | m | `her/kerala_project/data/srtm/srtm_elevation_landonly_era5grid.nc` (`Band1`) |
| `dh_dx`, `dh_dy` | SRTM terrain gradients (east–west, north–south) | m/m | `her/kerala_project/data/srtm/srtm_gradients_landonly_era5grid.nc` |
| land mask | land fraction > 0.5 | – | `her/kerala_project/data/common_grid/land_mask_kerala.nc` (`sftlf`) |

* **Land cells:** all 225, including the 11 cells that were "uncertain" in the regional classification. No region labels are used.
* **Latitude and longitude are not used as inputs.** Otherwise the model could memorise which cells are wet instead of learning from physical conditions.

## 2. Method

### 2.1 Samples

Each sample is **one grid cell on one day**: 225 cells × 122 days = 27,450 samples.
The inputs are that cell's values on that day; the terrain values are the same on every day.

### 2.2 Train/test split (chronological)

| Set | Period | Days | Samples |
|---|---|---|---|
| Training | 1 June – 31 August | 92 | 20,700 |
| Test | 1–30 September | 30 | 6,750 |

The models are fitted on the training set only and evaluated on September, which they have never seen.
The split is by time rather than random because neighbouring days and cells are nearly identical. A random split would put near-copies of the test samples into the training set and overestimate skill.

### 2.3 Models

**Mean baseline** (`DummyRegressor(strategy="mean")`): ignores all inputs and predicts the June–August mean rainfall for every cell and day. A useful model must beat it.

**Multiple linear regression:**

rain = β₀ + β₁·u + β₂·v + β₃·q + β₄·elevation + β₅·∂h/∂x + β₆·∂h/∂y

One set of coefficients for the whole grid. It can only add the inputs with fixed weights, so it cannot represent the product of wind and slope (u·∂h/∂x + v·∂h/∂y) that drives orographic lifting.

**Random forest** (`RandomForestRegressor`): averages many decision trees. Each tree is trained on a bootstrap sample of the training data and asks a series of yes/no questions about the inputs. Its prediction is the mean rainfall of the training samples in the leaf a sample ends up in. The forest can represent thresholds and interactions between inputs.

| Setting | Value | Meaning |
|---|---|---|
| `n_estimators` | 100 | number of trees |
| `max_depth` | 14 | maximum number of questions from the top of a tree to a leaf |
| `min_samples_leaf` | 5 | minimum number of training samples per leaf |
| `max_features` | 0.8 | share of inputs available at each split |
| `random_state` | 42 | fixed random seed, so results are reproducible |
| `n_jobs` | 2 | processor cores used |

### 2.4 Scores

* **RMSE:** root mean squared error (mm/day); large errors weigh more.
* **MAE:** mean absolute error (mm/day).
* **R²:** fraction of variance explained, relative to predicting the mean of the evaluated data. 0 = no better than the mean, negative = worse.

Models are compared on **test** scores only. The train–test difference indicates overfitting.

## 3. Results

| Model | Train R² | **Test R²** | Test RMSE (mm/day) | Test MAE (mm/day) |
|---|---|---|---|---|
| Mean baseline | 0.000 | **−0.009** | 13.83 | 8.87 |
| Linear regression | 0.181 | **0.104** | 13.03 | 8.57 |
| Random forest | 0.724 | **0.229** | 12.09 | 7.92 |

* **The random forest is the best model on unseen data.** Its test R² is about twice that of the linear regression, and it lowers the RMSE from 13.8 (baseline) to 12.1 mm/day. Nonlinear effects and interactions between the inputs therefore matter.
* **The linear regression is weak but does not overfit** (train 0.18, test 0.10). Its limit is its additive form.
* **The random forest overfits.** Train R² 0.72 against test R² 0.23. Small leaves (`min_samples_leaf = 5`) and near-identical neighbouring samples let it memorise training noise. Only the test R² is a measure of skill.
* **The baseline's test R² is slightly negative** because the June–August mean is not the September mean.
* **About 77 % of the daily variance remains unexplained.** Daily rain at a single 30 km cell is dominated by convection and weather systems that daily-mean 700 hPa wind, humidity and terrain do not capture.
* **The R² mixes spatial and temporal variation** (wet vs dry places, and wet vs dry days). It is not directly comparable with the earlier per-cell (median R² 0.007), regional (0.17–0.22) or seasonal spatial (0.44) regressions, which had different targets and were evaluated on their own fitting data.

## 4. Scatterplot: observed vs random forest, September

`rf_observed_vs_estimated.png` shows each of the 6,750 test samples: observed GPM rainfall (x) against the forest's prediction (y), with the 1:1 line.

* **Most samples lie in a dense cluster near zero** (observed 0–20, predicted 0–30 mm/day). Overlapping points hide how many there are.
* **Heavy rain is strongly underestimated.** Observed values of 60–150 mm/day are mostly predicted as 10–50 mm/day. The highest prediction is about 74 mm/day, while observations reach about 150 mm/day.
* **Dry and light-rain cell-days are overestimated**, with predictions up to about 30 mm/day and occasionally more.
* **The scatter grows with rainfall amount**, so the few heavy-rain days dominate the RMSE.
* **No negative predictions**, because the forest averages observed (non-negative) training values.
* **Predictions tend to be higher where more rain was observed, but far less steeply than the 1:1 line.** The plot alone shows this only weakly; a table of mean predictions per observed-rainfall range (planned) checks it.

**Why the predictions are compressed toward the middle:** the forest predicts the average rainfall of past cases with similar inputs. Under similar conditions rain varied from little to very much, so the prediction is an intermediate value. The forest also cannot predict beyond the averages it learned (no extrapolation), and the inputs do not contain the small-scale information that makes a single cell-day extreme. GPM IMERG is also less reliable over steep terrain.

**Note on interpretation:** with observations on the x-axis, even a model that predicts the correct average looks flatter than 1:1. A calibration plot (mean observed rainfall per range of predicted values) is the fairer check of bias and is planned.

## 5. Limitations

* One season and one test month. September is the monsoon withdrawal and differs from June–August, so another test month could give a different R².
* The forest overfits. Larger leaves would probably narrow the gap; the settings are kept unchanged so that the next run differs only by M_oro.
* No uncertainty estimate for the scores yet.
* Daily means, no time lag between atmospheric inputs and rainfall, and about 30 km cells that smooth the Ghats.
* Associations, not causation.

## 6. Outputs

Written to `mine/random_forest/`:

| File | Content |
|---|---|
| `model_comparison.csv` | RMSE, MAE and R² for each model, train and test |
| `september_predictions.csv` | observed rain and the three models' predictions for every September cell-day (`time`, `lat`, `lon`, `rain`, `baseline_prediction`, `linear_prediction`, `rf_prediction`) |
| `rf_observed_vs_estimated.png` | scatterplot described in section 4 |


## 7. Next steps

1. Add **M_oro** as a 7th input with the same settings and split, and compare with this 6-input run.
2. Table of mean predictions per observed-rainfall range, and a calibration plot.
3. Permutation importance to show which inputs the forest relies on.
4. Optionally, leave-one-month-out testing and larger leaves to reduce overfitting.
EOF





# Random Forest Rainfall Analysis — Kerala / Western Ghats

## Objective

Evaluate whether Random Forest regression can estimate daily monsoon rainfall more accurately than multiple linear regression using atmospheric and topographic predictors.

## Study area and datasets

- **Region:** Kerala and Western Ghats, India (72–79°E, 7–14°N).
- **Period:** June–September 2020 (JJAS).
- **ERA5:** Daily 700-hPa eastward wind (u), northward wind (v), and specific humidity (q).
- **SRTM:** Terrain elevation and eastward/northward elevation gradients.
- **GPM IMERG:** Daily precipitation estimates.
- **Common grid:** 25 × 25, with 225 selected land cells.

Each model observation represents one land grid cell on one day.

## Model methodology

Three models were compared using the same six input variables:

1. Mean-rainfall baseline.
2. Multiple linear regression.
3. Random Forest regression.

The dataset was divided chronologically:

- **Training:** June–August 2020 (92 days).
- **Testing:** September 2020 (30 days).

The Random Forest uses 100 trees, a maximum depth of 14, and a minimum of five samples per leaf.

This experiment estimates rainfall using same-day atmospheric information. It is not yet an operational weather forecast.

## Model performance

### September 2020 test results

| Model | RMSE (mm/day) | MAE (mm/day) | R² |
|---|---:|---:|---:|
| Mean baseline | 13.8297 | 8.8690 | -0.0091 |
| Linear regression | 13.0290 | 8.5654 | 0.1044 |
| Random Forest | 12.0864 | 7.9217 | 0.2293 |

Random Forest achieved the lowest test RMSE and MAE and the highest test R² among the three models.

Its training R² was 0.7244, compared with a September test R² of 0.2293, indicating a substantial generalization gap.

## September spatial rainfall comparison

![September 2020 spatial rainfall comparison](figures/september_spatial_comparison.png)

The figure compares September mean daily rainfall across four panels:

**A. GPM observed rainfall**

The observations show a pronounced wet region toward the western part of the domain, particularly in the northwest, with generally lower rainfall farther east.

**B. Multiple linear regression**

The linear model reproduces some spatial variation but displays irregular local rainfall estimates and noticeable differences from the observed pattern.

**C. Random Forest regression**

Random Forest reproduces the broad wet-western/drier-eastern rainfall pattern. However, it underestimates rainfall in parts of the wettest northwestern region and does not reproduce all local spatial details.

**D. Random Forest bias**

Bias is defined as:

`Bias = Random Forest prediction − GPM observation`

- Negative values (blue) indicate underestimation.
- Positive values (red) indicate overestimation.
- Values near zero indicate small mean bias, but not necessarily small daily errors.

The strongest negative mean biases are visible in parts of the northwestern wet region. Localized positive biases appear in some southern and inland cells.

## Interpretation

Random Forest performs better than multiple linear regression according to the overall September test metrics, suggesting that nonlinear relationships and predictor interactions may be useful for estimating rainfall.

The spatial comparison shows that Random Forest captures part of the large-scale precipitation distribution, but its performance remains limited in some locations.

These results do not prove that the model has learned the physical mechanisms responsible for orographic precipitation.

## Limitations

- Only JJAS 2020 was analyzed.
- Testing was limited to September 2020.
- Input variables represent only a subset of the atmospheric processes influencing rainfall.
- ERA5 and the common grid may smooth local terrain and precipitation features.
- Nearby grid cells and consecutive days are not statistically independent.
- September-mean maps cannot establish performance during individual heavy-rainfall events.

## Future analysis

Potential next steps include daily rainfall time-series comparisons, spatial RMSE maps, heavy-rainfall evaluation, and predictor-importance analysis. These are not included in the present figure.

## Figure

`figures/september_spatial_comparison.png`

Generated from saved September grid-cell predictions without retraining the models.
