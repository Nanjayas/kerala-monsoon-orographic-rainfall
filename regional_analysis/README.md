# Regional Analysis — Kerala Monsoon JJAS 2020

## Objective

Investigate the relationship between terrain-related moist-upslope forcing and daily GPM IMERG precipitation over coastal, windward and leeward regions of Kerala and the Western Ghats.

## Data and methodology

- **ERA5:** Daily atmospheric wind and specific humidity at 700 hPa.
- **SRTM:** Terrain elevation and topographic gradients.
- **GPM IMERG:** Daily precipitation.
- **Analysis period:** June–September 2020 (122 days).
- **Common grid:** ERA5 grid, with 225 selected land cells.

The moist-upslope index is calculated using specific humidity and the positive component of terrain-forced vertical-motion proxy:

\[
M=q\max(u\,dh/dx+v\,dh/dy,0).
\]

### Regional classification

We initially estimated the mountain ridge using the maximum terrain elevation in each latitude row. An alternative method restricted the ridge search to 1.5° east of the westernmost land cell.

The methods disagreed at two latitude rows. The 11 cells whose windward/leeward assignments disagreed were classified as uncertain and excluded from regional regression.

| Region | Cells |
|---|---:|
| Coastal | 30 |
| Windward | 48 |
| Leeward | 136 |
| Uncertain / excluded | 11 |

The regional boundaries are provisional and require further geographical validation.

## Regional linear regression

For each region, daily spatial averages of moist-upslope forcing and precipitation were calculated. Separate ordinary least-squares regressions were fitted using 122 daily observations.

| Region | Pearson | Spearman | R² | RMSE (mm/day) |
|---|---:|---:|---:|---:|
| Coastal | 0.4651 | 0.5392 | 0.2163 | 14.5826 |
| Windward | 0.4180 | 0.3699 | 0.1747 | 10.5978 |
| Leeward | 0.0477 | 0.0564 | 0.0023 | 4.7537 |

## Preliminary interpretation

The coastal and windward regions show moderate positive daily associations. The provisional leeward region shows almost no linear association.

These results are descriptive, in-sample analyses and do not establish causation or forecasting skill.

Conventional significance tests require caution because consecutive monsoon days may exhibit temporal autocorrelation.

## Next steps

- Inspect regional scatterplots and extreme rainfall observations.
- Investigate geographical uncertainties in the region classification.
- Assess autocorrelation-aware statistical significance.
- Extend the analysis across multiple monsoon seasons.
- Consider nonlinear models only after establishing appropriate validation procedures.

## Reproducibility

Scripts are stored in `scripts/`, figures in `figures/`, regression outputs in `results/`, and the agreement-based regional mask in `masks/`.

The scripts expect the original input datasets under `~/kerala_project/data/`; those large input datasets are not included in this GitHub directory.
