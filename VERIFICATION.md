# Verified behavior

The reorganized workflow was run offline against the archived experiment inputs
and reference products. Complete reproduction checks passed:

- Geology-1 and Sentinel-2 comparison indices: exact pixel equality against
  archived products on all common valid pixels (maximum absolute difference 0).
- Joint-valid masks: exact equality.
- Historical metric JSON and rounded manuscript targets: agreement.
- Original English figure layout/content: pixel-identical when rendered at the
  historical 240 dpi in memory.
- Delivered PNG/TIFF figures: 600 dpi; Figure 11 is 5150×5825 pixels and
  Figure 12 is 6317×5825 pixels. TIFFs are RGB with lossless LZW compression.
- Metadata-only validation creates no output directory.
- Existing output directories are rejected without modification.
- A deliberately mismatched STAC scene identifier is rejected before output.

| Metric | Water | Vegetation |
| --- | ---: | ---: |
| Common valid pixels | 790849 | 995440 |
| Intersection pixels | 146834 | 763309 |
| Union pixels | 192051 | 865435 |
| IoU | 0.7645573311255864 | 0.8819946038697303 |
| Recall relative to Sentinel-2 | 0.9838717242580792 | 0.9907686836158413 |
| NDVI Pearson r | Not a manuscript target | 0.9210285751481235 |

Environment: Python 3.12; NumPy 2.5.5; Rasterio 1.5.2; Matplotlib 3.11.2;
Pillow 13.0.0. The dependencies are pinned in requirements.txt.

Generated rasters, figures and detailed run logs are not bundled with this
code-only repository.

This validation establishes reproduction of the supplied archived analysis,
not ground-truth classification accuracy, complete satellite preprocessing,
or execution by the original cloud production platform. Exact rendered pixels
can depend on the plotting-library/font environment.
