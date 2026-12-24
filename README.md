# GEOSATCloud Experiment 3 reproduction

Offline, manifest-driven reproduction of the Geology-1 / Sentinel-2 NDWI and NDVI
comparisons in manuscript Figures 11 and 12. This repository contains code and
experiment configuration only. It preserves the original calculation order and
the original English figure layouts.

## Scope

Experiment manifest JSON + Geology-1 L4 bands + Sentinel-2 L2A crops / STAC records
→ metadata/grid validation → reflectance conversion → index calculation and grid
alignment → common-valid masks → threshold maps → IoU, recall and correlation
→ manuscript comparison figures.

Metadata identifies and configures inputs; metadata alone cannot produce imagery.
Inputs must already include L4 / L2A pixels. This code does not implement raw L0
decoding, L1–L4 corrections, the cloud platform, automatic data downloads, or
Experiments 1 and 2. The supplied Sentinel crops have a value band and an alpha
band; arbitrary full Sentinel SAFE products are not accepted directly.

## Install

Tested with Python 3.12. Install into a clean virtual environment:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Activate the virtual environment first, or replace python below with its Python
executable (.venv/Scripts/python.exe on Windows).

## Data placement and run command

This repository contains no satellite data. Keep data wherever you prefer; they
need not be copied into the repository. Pass their containing directory through
--data-root. Every input path in configs/experiment3_dataset.json is relative to
that directory. Edit those relative paths if your data are organized differently;
no author's computer paths are required.

For example, a generic data/ directory outside or inside the repository can use:

```text
data/
  inputs/
    water/
      geology1/                # the scene's B5 and B13 L4 GeoTIFFs
      sentinel2/
        <water-scene-1>/       # B03_2000px.tif, B08_2000px.tif,
                               # SCL_2000px.tif, stac_item.json
        <water-scene-2>/       # same four file types
    vegetation/
      geology1/                # the scene's B8 and B14 L4 GeoTIFFs
      sentinel2/
        may_20260510/           # B04_1000px.tif, B08_1000px.tif,
                               # SCL_1000px.tif, stac_item.json
```

Exact scene identifiers and file names are recorded in the manifest. These are
scientific product identifiers, not machine-specific paths. Input GeoTIFFs carry
coordinates and transforms; Sentinel STAC JSON supplies scene identity and date.

After activating the virtual environment:

```bash
python reproduce_experiment3.py --data-root data --output outputs/run1
```

Here data is only an example data-root name. The directory can be anywhere you
choose. The program does not download, copy or relocate inputs. All configured
input paths must remain within the selected data root.

The supplied manifest matches the associated product-validation data deposit:
https://doi.org/10.5281/zenodo.25570471. This repository does not download it.

### Optional checks against archived results

If reference products are available, retain their relative paths from the
manifest or update its reference entries, and add --verify-reference:

```bash
python reproduce_experiment3.py --data-root data --output outputs/checked_run --verify-reference
```

The example reference layout under the same data root is:

```text
water/                         # geology1_ndwi.tif, sentinel2_ndwi.tif,
                               # common_valid_mask.tif
vegetation/                    # geology1_ndvi.tif, sentinel2_ndvi.tif,
                               # common_valid_mask.tif
metadata/                      # water_original_metrics.json,
                               # vegetation_original_metrics.json
figures/                       # Figure11_NDWI_archived.png,
                               # Figure12_NDVI_archived.png
```

These references are optional when generating products and figures. They are
required only by --verify-reference; they are not included in this repository.

--case water or --case vegetation processes one case. --dpi defaults to 600.
--validate-only checks metadata and raster headers without writing outputs.
--manifest accepts a customized experiment JSON. The output directory must not
already exist; select a new directory for each run. Processing is entirely offline.

## Outputs

Each water/ or vegetation/ output subfolder contains:

- Geology-1 and Sentinel-2 aligned float32 index GeoTIFFs (NoData=-9999).
- Common-valid mask: 1 included, 0 excluded, no declared NoData.
- Two class masks: 1 water/vegetation, 0 other, 255 excluded.
- metrics.json and input_checksums.json.
- Figure11_NDWI or Figure12_NDVI as 600-dpi PNG and RGB/LZW TIFF, plus PDF.
- verification.json, recording reference comparisons when requested.

The run root contains resolved_metadata.json and run_summary.json. A completed
--verify-reference run must exit successfully and report all_reference_checks_passed=true.
Verification failure returns a nonzero status and retains diagnostics.

## Expected manuscript results

| Metric | Water | Vegetation |
| --- | ---: | ---: |
| Common valid pixels | 790849 | 995440 |
| IoU | 0.7645573311 | 0.8819946039 |
| Recall relative to Sentinel-2 | 0.9838717243 | 0.9907686836 |
| NDVI Pearson r | Not a reported manuscript target | 0.9210285751 |

These are cross-satellite agreement measures, not accuracy against independent
ground truth. Correlation uses all common valid pixels, without vegetation
threshold filtering. Thresholds are NDWI>0 and NDVI>=0.2.

## Scientific processing details

- Water: B5/B13 → native-grid Geology-1 NDWI → average resampling to the S2 grid.
- Vegetation: average resampling of B8/B14 separately → Geology-1 NDVI.
- The two operations do not commute; native NDVI followed by resampling will not
  in general reproduce Figure 12.
- Sentinel reflectance follows the archived conversion (DN-1000)/10000. Accepted
  SCL classes are 4,5,6,7; alpha>0, nonnegative reflectance and band sum>0.001 apply.
- S2 mosaicking uses lexicographic scene order and first alpha-valid, positive-DN
  observation before SCL filtering.
- The original water procedure treats native NDWI=0 as fill during resampling.
  This is retained for historical reproducibility. Valid index zeros may exist;
  reassess this convention for new research rather than silently changing it.
- Vegetation L4 zeros/65535 are fill; after alignment, positive bands and sum>1
  are required in the original stored-value scale. L2 radiance coefficients are
  not applied to L4.
- Original crop generation/resampling before these input subsets is not documented
  by this repository and is not reconstructed.
- Figures retain original color ranges, fonts, masks, extent, layout and captions.
  --verify-reference also renders at the historical 240 dpi in memory and compares
  every pixel with the archived PNG; the delivered figures are exported at 600 dpi.
  Rendering may differ with font/library versions on other systems.

## Metadata, provenance and license

See configs/README.md and PROVENANCE.md. No local absolute paths or credentials
are required. Input metadata is read as data, never executed. Data are not bundled
and no redistribution rights are inferred from file availability.

This is a reproducibility analysis workflow, not evidence that the original
cloud production platform executed these exact steps. In particular, the source
NDVI record identifies an independent comparison script; direct platform export
has not been verified.

No software license has been chosen. The rights holder must select an appropriate
license before releasing for reuse; a dataset license does not automatically
license this repository. Dependencies retain their own licenses.

## GitHub upload

Suggested name: geosatcloud-experiment3.
Description: Manifest-driven reproduction of Geology-1/Sentinel-2 NDWI and NDVI
products, agreement metrics, and manuscript Figures 11–12.

Upload the code, configuration and documentation in this folder. Do not upload
imagery, virtual environments or generated outputs. 
