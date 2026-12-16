
# Kerala Monsoon Rainfall: Statistical and Machine Learning Analysis

## 1. Research objective

Investigate the relationship between atmospheric conditions,
Western Ghats topography, and southwest monsoon precipitation
over Kerala.

Data sources:
- ERA5 reanalysis: horizontal wind and specific humidity
- GPM IMERG: daily precipitation
- SRTM: elevation and terrain gradients

Study domain: 72–79°E, 7–14°N
Common grid: 25 × 25
Selected land cells: 225
Monsoon season: June–September (JJAS)

## 2. Seasonal spatial analysis — JJAS 2020

We first investigated the relationship between the seasonal
moist-upslope index and accumulated rainfall across land cells.

Orographic uplift proxy:

w_oro = u * dh_dx + v * dh_dy

Moist-upslope index:

M_oro = q * max(w_oro, 0)

Main results:
- Pearson correlation: 0.664
- Spearman correlation: 0.726
- Regression R²: 0.441

These results describe spatial differences in seasonal rainfall,
not independent-year prediction skill.

## 3. Daily spatial and temporal analysis — JJAS 2020

We then investigated the relationship at daily resolution.

Two complementary approaches were considered:

1. Daily spatial regression: separately fit a regression across
   land cells on each of the 122 monsoon days.
2. Grid-cell temporal regression: separately examine rainfall
   variations across 122 days at each land location.

The relationship varies substantially across days and locations.
Seasonal spatial correlations therefore do not directly describe
daily rainfall estimation performance.

## 4. Combined spatial–temporal modelling

We pooled daily observations from all 225 land cells and 122
days of JJAS 2020.

Total training observations: 27,450

Models:
- Simple linear regression using M_oro
- Multiple linear regression with six predictors
- Random Forest with six predictors
- Multiple linear regression with seven predictors
- Random Forest with seven predictors

Six predictors:
u, v, q, elevation, dh_dx, dh_dy

Seventh predictor:
M_oro = q * max(u * dh_dx + v * dh_dy, 0)

Random Forest configuration:
- n_estimators = 100
- max_depth = 14
- min_samples_leaf = 5
- max_features = 0.8
- random_state = 42

## 5. Model training — JJAS 2020

| Model | Training R² |
|---|---:|
| Simple linear (M_oro) | 0.1345 |
| Multiple linear 6 | 0.1673 |
| Multiple linear 7 | 0.2062 |
| Random Forest 6 | 0.7027 |
| Random Forest 7 | 0.7051 |

Training performance describes fit to observations used
to estimate the models. It is not independent validation.

## 6. Independent-year evaluation — JJAS 2021

The models fitted on 2020 observations were applied to
the 2021 monsoon without retraining.

| Model | Test R² | RMSE (mm/day) | MAE (mm/day) |
|---|---:|---:|---:|
| Multiple linear 6 | 0.1372 | 11.5180 | 7.2909 |
| Multiple linear 7 | 0.1767 | 11.2513 | 6.9157 |
| Random Forest 6 | 0.2564 | 10.6932 | 6.2321 |
| Random Forest 7 | 0.2631 | 10.6451 | 6.2065 |

The 2020-mean rainfall baseline achieved a 2021
test R² of -0.0187.

## 7. Main findings

- Random Forest outperformed multiple linear regression
  on the 2021 evaluation dataset.
- Adding the moist-upslope index improved the linear model
  more noticeably than Random Forest.
- All models substantially underestimated many heavy-rainfall
  observations.
- Random Forest had a substantial training-to-test performance gap.
- The seven-predictor comparison is exploratory because
  the 2021 results were inspected during model development.

## 8. Scientific limitations

- The index M_oro is a proxy for moisture-weighted upslope
  flow, not a direct measurement of vertical velocity.
- Same-day atmospheric inputs were used to estimate rainfall.
  These experiments are not advance operational forecasts.
- Independent testing over additional years is needed.
- Prediction errors for extreme rainfall need further analysis.
- Spatial and temporal dependence should be considered when
  assessing uncertainty and statistical significance.

## 9. Repository organization

- scripts/: Statistical analysis, model fitting, evaluation,
  and plotting scripts.
- figures/: Selected seasonal, daily, and model-comparison plots.
- results/: Numerical results and evaluation metrics.

Raw datasets and serialized model binaries are not included.
```

