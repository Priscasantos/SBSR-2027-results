# SBSR 2027 — data package for the GitHub Pages update

Static data bundle behind the SBSR 2027 article page: PAM (IBGE/SIDRA municipal
crop statistics) allocated to Brazilian biomes by **areal weighting**, compared
against MapBiomas crop area, plus the planted-vs-harvested sensitivity analysis.

**Spatial method.** The biome series is **areal-weighted**, not centroid-based.
Each municipal PAM total is split across the biomes by the fraction of the
municipality's area falling in each biome (`w_ij = a_ij / sum_k a_ik`, so
`sum_j w_ij = 1`). The centroid assignment that predates it is a separate,
legacy path and is **not** used anywhere in this package. Because the weights
are normalized per municipality, the six biome values of a year sum exactly to
the sum of municipal totals, which is what the `Brazil` row reports.

Period covered: **2000–2025** (26 years) for the PAM series; **2020–2025**
(6 years) for the PAM-vs-MapBiomas comparison and ratio tables.

## Inventory

| File | Rows | Columns | Source in the repository |
|---|---|---|---|
| `pam_biome_series_2000_2025.csv` | 182 | 8 | `estatisticas_biomas/ponderado/csv_por_ano/estatisticas_ponderado_<year>.csv` (+ `dados_sidra/agricultura_brasil/PB_<year>_API.csv` for the `Brazil` check) |
| `pam_mb_comparison_2020_2025.csv` | 42 | 10 | `graphics_SBSR_2027/comparacao/dados/comparacao_pam_mb_2020_2025.csv` (verbatim copy) |
| `sensitivity_series_by_biome.csv` | 182 | 6 | `graphics_SBSR_2027/sensibilidade/dados/series_duplas_bioma_ano.csv` (verbatim copy) |
| `sensitivity_gap_by_year.csv` | 182 | 4 | `graphics_SBSR_2027/sensibilidade/dados/gap_by_year.csv` (verbatim copy) |
| `sensitivity_ratio_planted_harvested.csv` | 42 | 6 | `graphics_SBSR_2027/sensibilidade/dados/sensitivity_ratio.csv` (verbatim copy) |
| `sensitivity_municipal_equality.csv` | 26 | 8 | `graphics_SBSR_2027/sensibilidade/dados/municipal_equality_by_year.csv` (verbatim copy) |
| `docs/figuras/figC02b_niveis_com_gap_Mha.png` | n/a | n/a | `graphics_SBSR_2027/comparacao/figuras/figC02b_niveis_com_gap_Mha.png` |
| `docs/figuras/figC01b_razao_pam_mb.png` | n/a | n/a | `graphics_SBSR_2027/comparacao/figuras/figC01b_razao_pam_mb.png` |
| `docs/figuras/figC02b_niveis_com_gap_Mha.pdf` | n/a | n/a | `graphics_SBSR_2027/comparacao/figuras/figC02b_niveis_com_gap_Mha.pdf` |
| `docs/figuras/figC01b_razao_pam_mb.pdf` | n/a | n/a | `graphics_SBSR_2027/comparacao/figuras/figC01b_razao_pam_mb.pdf` |

Copies marked *verbatim* keep the original column names and row order; nothing
was recomputed. Their provenance is recorded here and in `../manifest.json`.

### `pam_biome_series_2000_2025.csv` — columns and derivation

Header: `year,biome,planted_ha,harvested_ha,planted_mha,harvested_mha,diff_mha,diff_pct`

Row layout: 26 years × (6 biomes + 1 `Brazil` row) = **182 data rows**.
Within each year the six biomes are alphabetical (`Amazônia`, `Caatinga`,
`Cerrado`, `Mata Atlântica`, `Pampa`, `Pantanal`) and the aggregate row
`Brazil` comes last; years ascend from 2000 to 2025. (The brief anticipated 208
rows, i.e. 182 + 26; 182 is already the 7-rows-per-year total — 6 biomes × 26 =
156 plus 26 `Brazil`. A 208-row file would need a seventh biome, and Brazil has
six in this dataset; the article's own sensitivity package is likewise 182 rows.)

| Column | Unit | Rule |
|---|---|---|
| `year` | — | 2000–2025 |
| `biome` | — | biome name as published, or `Brazil` for the aggregate |
| `planted_ha` | ha | `area_plantada_ha`, coerced with `pd.to_numeric(errors="coerce")`, written with 2 decimals |
| `harvested_ha` | ha | `area_colhida_ha`, same treatment, 2 decimals |
| `planted_mha` | Mha | `planted_ha / 1e6`, 6 decimals |
| `harvested_mha` | Mha | `harvested_ha / 1e6`, 6 decimals |
| `diff_mha` | Mha | `planted_mha - harvested_mha`, 6 decimals |
| `diff_pct` | % | `100 * diff_mha / planted_mha`, computed from unrounded hectares, 6 decimals |

`Brazil` = sum of the six biome rows of the same year, **for both variables**.
No other aggregation, weighting or rescaling is applied: the biome values are
the published areal-weighted estimates rounded only for display.

Rounding choice: hectares keep 2 decimals (the source values carry fractional
hectares from the weighting); Mha and percentages keep 6 decimals, i.e. 1 ha and
1e-6 percentage points of resolution — enough for the site tables to be
reconciled against the source CSVs to the hectare. Each biome value is rounded
from its own full-precision source value; the `Brazil` row is then the sum of
those **already rounded** biome rows, so every year is exactly additive (sum of
the six printed rows = printed `Brazil`) and can differ from the unrounded
source total by at most 0.03 ha (six rows × 0.005 ha).

Counts, one line per CSV: `pam_biome_series_2000_2025.csv` 182 rows / 8 columns · `pam_mb_comparison_2020_2025.csv` 42 / 10 · `sensitivity_series_by_biome.csv` 182 / 6 · `sensitivity_gap_by_year.csv` 182 / 4 · `sensitivity_ratio_planted_harvested.csv` 42 / 6 · `sensitivity_municipal_equality.csv` 26 / 8.

### Ratio direction (important for the charts)

`ratio_planted` / `ratio_harvested` in `sensitivity_ratio_planted_harvested.csv` are **fractional**
(PAM area divided by MapBiomas crop area), not percentages, and they are mostly
above 1; a small set of biome-years, notably **Pampa 2020**, fall below 1
(0–1 range must not be clipped to 0–100%). The `diff_pct` column of
`pam_biome_series_2000_2025.csv` is a percentage (planted minus harvested, relative to planted) and
ranges 0–13% at biome level.

## Validation performed

**(1) Biome sum versus the national control.** For every year the six biome
rows were summed and compared with `area_plantada` / `area_colhida` of
`dados_sidra/agricultura_brasil/PB_<year>_API.csv`. All 26 years have a PB file; no year is missing.

| Year | Σ planted (ha) | PB planted (ha) | Δ planted (ha) | Σ harvested (ha) | PB harvested (ha) | Δ harvested (ha) |
|---|---|---|---|---|---|---|
| 2000 | 51819157.00 | 51819125 | +32.00 | 50197381.98 | 50197382 | 0.00 |
| 2001 | 51637167.00 | 51637167 | 0.00 | 50326021.00 | 50326021 | 0.00 |
| 2002 | 54508209.00 | 54511629 | -3420.00 | 53155306.00 | 53158726 | -3420.00 |
| 2003 | 58460983.01 | 58460983 | 0.00 | 57659848.99 | 57659849 | 0.00 |
| 2004 | 63036966.01 | 63036966 | 0.00 | 61998723.00 | 61998723 | 0.00 |
| 2005 | 64319313.01 | 64319313 | 0.00 | 62646335.99 | 62646336 | 0.00 |
| 2006 | 62566280.00 | 62563908 | +2372.00 | 61351847.00 | 61349475 | +2372.00 |
| 2007 | 62338729.99 | 62338730 | 0.00 | 61666453.00 | 61666453 | 0.00 |
| 2008 | 65527803.99 | 65527804 | 0.00 | 64616551.00 | 64616551 | 0.00 |
| 2009 | 65721599.99 | 65721594 | +5.99 | 64577283.00 | 64577283 | 0.00 |
| 2010 | 65374142.00 | 65374591 | -449.00 | 64550603.01 | 64550603 | 0.00 |
| 2011 | 68157388.00 | 68158023 | -635.00 | 67272095.99 | 67272096 | 0.00 |
| 2012 | 69221503.00 | 69221503 | 0.00 | 67377142.99 | 67377143 | 0.00 |
| 2013 | 72440414.00 | 72440414 | 0.00 | 71294379.00 | 71294379 | 0.00 |
| 2014 | 76230863.99 | 76230864 | 0.00 | 75371801.00 | 75371801 | 0.00 |
| 2015 | 76951269.01 | 76951269 | 0.00 | 75987565.01 | 75987565 | 0.00 |
| 2016 | 77337268.00 | 77337268 | 0.00 | 75459762.00 | 75459762 | 0.00 |
| 2017 | 78990210.01 | 78990210 | 0.00 | 78199476.00 | 78199476 | 0.00 |
| 2018 | 78586195.01 | 78586195 | 0.00 | 77898975.00 | 77898975 | 0.00 |
| 2019 | 81209857.00 | 81209857 | 0.00 | 80610018.00 | 80610018 | 0.00 |
| 2020 | 83384866.01 | 83384866 | 0.00 | 83126902.00 | 83126902 | 0.00 |
| 2021 | 86495522.00 | 86495522 | 0.00 | 85664672.00 | 85664672 | 0.00 |
| 2022 | 91302489.00 | 91302489 | 0.00 | 90612864.00 | 90612864 | 0.00 |
| 2023 | 96200556.00 | 96200556 | 0.00 | 95730442.99 | 95730443 | 0.00 |
| 2024 | 97285169.00 | 97285169 | 0.00 | 96415425.01 | 96415425 | 0.00 |
| 2025 | 101352163.99 | 101352164 | 0.00 | 100646476.99 | 100646477 | 0.00 |

Largest absolute deviation: **3,420.00 ha**. Six years exceed the strict
0.5 ha absolute tolerance used for this check —
2000, 2002, 2006, 2009, 2010, 2011 — with the largest being 3,420 ha
(2002, 0.0063% relative). These are the deviations already recorded, and
classified `OK`, in `estatisticas_biomas/ponderado/relatorio_validacao.csv`,
whose published tolerance is 0.01% relative rather than 0.5 ha absolute. They
originate in the source data (national PAM total rounded independently of the
municipal rows), not in this bundle: apart from the ±0.03 ha rounding described
above, the biome rows reproduce the source CSVs exactly.

**(2) Row counts.** 182 / 42 / 182 / 182 / 42 / 26 data rows for the six CSVs
(series, PAM-vs-MapBiomas, sensitivity series, gap, ratio, municipal parity), as
listed in the inventory above; 26 + 6 years and 6 + 1 territories fully account
for them.

**(3) Planted ≠ harvested.** In no year do the national planted and harvested
areas coincide. The smallest national gap over 2000–2025 is **257,964.01 ha**
(2020), far above the 100 ha floor.

**(4) 2020–2025 national `diff_pct`.** Tolerance 0.002 percentage points.

| Year | Expected (%) | Computed (%) | Δ (p.p.) | Result |
|---|---|---|---|---|
| 2020 | 0.309 | 0.309366 | +0.000366 | pass |
| 2021 | 0.961 | 0.960570 | -0.000430 | pass |
| 2022 | 0.755 | 0.755319 | +0.000319 | pass |
| 2023 | 0.489 | 0.488680 | -0.000320 | pass |
| 2024 | 0.894 | 0.894015 | +0.000015 | pass |
| 2025 | 0.696 | 0.696272 | +0.000272 | pass |

**(5) Repository untouched.** Every artifact in this package was written to a
scratch directory outside this repository; `git status --short` in the repository
shows only the three pre-existing modifications that were already present before
this run.

## Figures

| File | Format | Size | Notes |
|---|---|---|---|
| `docs/figuras/figC02b_niveis_com_gap_Mha.png` | PNG, 2077×1896 px | 298,441 B | 300 dpi, RGBA — article Figure 2 |
| `docs/figuras/figC01b_razao_pam_mb.png` | PNG, 975×828 px | 78,263 B | 300 dpi, RGBA — article Figure 3 |
| `docs/figuras/figC02b_niveis_com_gap_Mha.pdf` | PDF | 21,684 B | MediaBox 498.659×455.466 pt (6.926×6.326 in) |
| `docs/figuras/figC01b_razao_pam_mb.pdf` | PDF | 15,845 B | MediaBox 234.176×199.123 pt (3.252×2.766 in) |

Both are vector/raster pairs of the same chart: `figC02b` shows PAM and
MapBiomas crop-area levels with the gap (Mha), `figC01b` the PAM/MapBiomas ratio.

## Licensing

- **SIDRA/PAM-derived** (`pam_biome_series_2000_2025.csv`, `sensitivity_series_by_biome.csv`, `sensitivity_gap_by_year.csv`,
  `sensitivity_municipal_equality.csv`): public domain.
- **MapBiomas-derived** (`pam_mb_comparison_2020_2025.csv`, `sensitivity_ratio_planted_harvested.csv`, both figures): CC BY-SA 4.0,
  because they carry MapBiomas crop-area figures or ratios against them.

Attribute MapBiomas Collections and IBGE/SIDRA when reusing.

## Reproducing this package

The package was assembled from the private `sidra-automation` repository by
two staging scripts that are **not published here**: `build_package.py` (writes
the CSVs and copies the figures) and `gen_docs.py` (writes the inventory tables
and `../manifest.json`). `build_package.py` reads the source repository
read-only and writes nothing into it. `validation_report.json`, kept with the
staging package, holds the raw per-year check that both scripts quote.

## Checksums (SHA-256)

| File | SHA-256 |
|---|---|
| `pam_biome_series_2000_2025.csv` | `8f22a302a8b0fe96f5f7498d717f523da619d98fd930af23c6c0817cdd5b0665` |
| `pam_mb_comparison_2020_2025.csv` | `b12a956a69ab6afb67bf27d79edec30707492efab415bc31e33f4ba52bdd6808` |
| `sensitivity_series_by_biome.csv` | `8bab308dd95a134da670eb7b04af8989d25891fb9baecf371750337d2c247a1a` |
| `sensitivity_gap_by_year.csv` | `8c852b15bfa5aadd62eb2631f05ab51c14351c3bb016978f0266fac854479ade` |
| `sensitivity_ratio_planted_harvested.csv` | `0e16a0808519c94f4f2670345e8977a915796ee0654f41867da3bdef4a932689` |
| `sensitivity_municipal_equality.csv` | `58edfebcc48f9a89c0048ca8774624c5df1cd460000854e92ca905eda4807710` |

Generated on 2026-11-30.
