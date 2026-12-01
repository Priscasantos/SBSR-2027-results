# SBSR 2027 — supporting data

Static website and curated data package behind the SBSR 2027 article that
compares two independent estimates of crop area in Brazil's six biomes,
2020–2025:

- **PAM/IBGE** — municipal crop statistics from SIDRA/PAM (2000–2025),
  allocated to biomes by **areal weighting**;
- **MapBiomas Collection 11** — crop classes 19 (temporary) and 36 (perennial)
  on the 30 m Brazil Albers grid (2020–2025).

The site presents nine CSV tables as filterable pages, publishes the six JSON
metadata files and twelve figures — the paper's three figures (1–3) and nine
supplementary figures — and records the provenance, checksums and the key
numbers quoted in the text. It is a **read-only snapshot** of data processed in
the private `sidra-automation` repository; the pipeline code, rasters and
shapefiles are not distributed here.

Published at <https://priscasantos.github.io/SBSR-2027-results/>.

## Site layout

```
.
├── README.md
├── CITATION.cff
├── LICENSE                       # CC BY-SA 4.0 (derived data)
├── .gitignore
├── docs/                         # GitHub Pages root
│   ├── .nojekyll
│   ├── index.html                # home
│   ├── licenca.html              # licence and attribution
│   ├── estilo.css
│   ├── dados/
│   │   ├── manifest.json         # 32 entries: path, rows, columns, sha256, bytes
│   │   ├── checksums.sha256      # 38 canonical files, sha256sum -c format
│   │   ├── key-numbers.json      # claims sheet: every number cited on the site
│   │   ├── col11/                # 3 CSV + 6 JSON (frozen)
│   │   └── sidra/                # 6 CSV + README.md (frozen)
│   ├── figuras/                  # 12 PNG + 11 PDF originals, 33 responsive PNGs
│   └── tabelas/                  # 9 table pages
└── tools/
    └── verify_site.py            # stdlib-only site verifier
```

Eleven HTML pages: the home page, the licence page and nine table pages. The
nine CSVs total 833 data rows. `docs/dados/sidra/README.md` is the full column
dictionary and validation report; `docs/dados/key-numbers.json` maps each number
quoted on the site to its file and column.

## Data sources and method

- **PAM/IBGE (SIDRA)** — Produção Agrícola Municipal, municipal
  level, 2000–2025. Public data.
- **MapBiomas Collection 11** — annual 30 m land use and land cover mosaics,
  2020–2025; crop codes aggregated into synthetic classes 19 and 36.
- **Biome estimates** — `w_ij = a_ij / Σ_k a_ik`: each municipal PAM total is
  split across the six biomes by the fraction of the municipality's area in
  each biome. Weights are normalised per municipality, so the six biome values
  of a year sum exactly to the sum of municipal totals. The `Brazil` row in
  every table is that sum.
- **Grid** — Brazil Albers Equal Area Conic (EPSG:10857), 30 m, 900 m² per
  pixel; the biome mask is rasterised on the same grid.
- The centroid assignment used by the earlier pipeline is a legacy path and is
  **not** used in any table or figure published here.

## Frozen inputs — do not edit

`docs/dados/col11/` and `docs/dados/sidra/` are **frozen, verbatim copies** of
the processed outputs. Do not edit, reformat, re-encode or rename files in
either directory: the checksums, the manifest and every table page depend on
their exact bytes. This includes Portuguese headers and labels such as
`Brasil (total)`, `ano` and `pam_plantada_ha`; the field maps on the table pages
explain them in English rather than translating the data.

If a source file must change, replace it from the upstream pipeline, regenerate
`checksums.sha256` and `manifest.json`, and update the affected table page and
claims sheet. Never patch a frozen CSV by hand.

## Updating the site

The site has no build step and no runtime dependency: the HTML is static and
every path is relative, so it works both on GitHub Pages and when opened from
disk.

1. **Copy the new data** from the private `sidra-automation` repository into
   `docs/dados/col11/` or `docs/dados/sidra/` (figures into `docs/figuras/`).
2. **Update the table page** under `docs/tabelas/` if row counts or values
   changed; the `<tbody>` is written out in full, one `<tr>` per CSV row. Update
   the page's `resumo` line (`N rows · M columns · period`) and the
   provenance block (row/column count and short SHA-256).
3. **Regenerate the checksums**, from the repository root:

   ```
   LC_ALL=C bash -c '
     sha256sum docs/dados/col11/*.csv docs/dados/col11/*.json \
               docs/dados/sidra/*.csv \
               docs/figuras/*.pdf docs/figuras/*.png \
     | grep -vE -- "-[0-9]+\.png$" | sort -k2 > docs/dados/checksums.sha256'
   ```

   The responsive `-400`/`-800`/`-1600` PNGs are encoder-dependent and are
   deliberately **not** listed.
4. **Refresh `docs/dados/manifest.json`** (path, rows, columns, `sha256`,
   `bytes`) and `docs/dados/key-numbers.json` if any quoted number changed.
5. **Run the verifier** (below) and fix every error before publishing.

`docs/dados/manifest.json` and the table HTML were produced by the private
builders `build_package.py` / `gen_docs.py`; those scripts are not part of this
repository, so steps 2–4 are manual here.

## Verifying the site

Python 3.10+ is enough; `tools/verify_site.py` uses the standard library only.

```
python3 tools/verify_site.py --strict
```

Expected output:

```
OK pages=11 tables=9 rows=833 manifest=32 checksums=38 lang=en errors=0
```

Individual modes can be combined, and each exits non-zero on failure:

| Flag | What it checks |
|---|---|
| `--links` | every relative `href`/`src`/`srcset` resolves; `#fragment` targets exist |
| `--lang` | every page is `lang="en"`; no Portuguese residue outside table cells, `<code>` and the biome/source allowlist |
| `--tables` | `<caption>`, `th scope` and `<tbody>` row count against the linked CSV, for all nine table pages |
| `--manifest` | manifest parses; every path exists; `sha256` and `bytes` match |
| `--checksums` | `checksums.sha256` covers and verifies the 38 canonical files |
| `--a11y` | one `<h1>`, `alt`/`width`/`height` on images, `label for` targets, `aria-live` on the filter counter |

The checksum file can also be checked directly:

```
sha256sum -c docs/dados/checksums.sha256
```

and the claims sheet is valid JSON:

```
python3 -c "import json;d=json.load(open('docs/dados/key-numbers.json'));print(len(d['numbers']))"
```

## GitHub Pages

Pages serves this repository from the **`main` branch, `/docs` folder**. The
`docs/.nojekyll` file is present so that files and directories beginning with
an underscore are served as-is. No GitHub Actions workflow is involved: pushing
to `main` publishes `docs/` directly.

## Licence and attribution

- **Derived data** under `docs/dados/` — [CC BY-SA
  4.0](https://creativecommons.org/licenses/by-sa/4.0/). See `LICENSE`.
- **MapBiomas Collection 11** — source data under the Collection 11 terms
  (<https://mapbiomas.org>); this derivative work is distributed under CC BY-SA
  4.0 and neither alters nor relicenses those terms.
- **SIDRA/PAM (IBGE)** — public data; attribution: “IBGE — Produção Agrícola
  Municipal (PAM)” (<https://sidra.ibge.gov.br/tabela/5457>).
- **Biome boundaries** — as used by the pipeline; see the project documentation
  for the original source.

When reusing, cite the original source of each dataset as well and state the
transformations applied: crop-class reclassification, areal weighting to biomes
and the time window.

## How to Cite

`CITATION.cff` is ready for GitHub's “Cite this repository” button. Cite the
package as:

Santos, P. A. dos; Adami, M.; Silva, I. L. (2026). IBGE's PAM and MapBiomas
agriculture area comparison across Brazilian biomes: 2020–2025 time series
[Dataset]. Supporting information for SBSR 2027, from article: “Agricultural
area estimates in Brazil: A comparison between national census and remote
sensing statistics at biome level”. São Paulo, Brazil.
[https://priscasantos.github.io/SBSR-2027-results/](https://priscasantos.github.io/SBSR-2027-results/)
[CC BY-SA 4.0 license].

BibTeX:

```bibtex
@dataset{santos2026pam,
  author    = {Azevedo dos Santos, Priscilla and Adami, Marcos and Silva, Igor Leite da},
  title     = {IBGE's PAM and MapBiomas agriculture area comparison across Brazilian biomes: 2020–2025 time series},
  year      = {2026},
  version   = {1.1.2},
  publisher = {GitHub},
  url       = {https://priscasantos.github.io/SBSR-2027-results/},
  license   = {CC-BY-SA-4.0},
  note      = {[Dataset]. From the article: Agricultural area estimates in Brazil: A comparison between national census and remote sensing statistics at biome level}
}
```

## Contact

Priscilla Azevedo dos Santos — GitHub:
[@Priscasantos](https://github.com/Priscasantos)
