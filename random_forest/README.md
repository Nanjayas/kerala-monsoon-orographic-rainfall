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
