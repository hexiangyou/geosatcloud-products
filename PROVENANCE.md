# Provenance

The processing rules and figure layouts originate from the study's archived
NDWI product-generation, water-comparison and vegetation-comparison implementations.
This repository assembles those rules into a standalone analysis workflow.

The scientific calculations were assembled into geosatcloud_exp3/pipeline.py,
using Rasterio's GDAL-backed average resampling in place of the water script's
direct GDAL call. Exact common-pixel checks are available to establish
whether this substitution reproduces the archived products in a given environment.

Original plot functions were copied and adapted into plotting.py. They read arrays
from the new pipeline, use metadata-provided dates and configurable output paths,
and export 600-dpi PNG/TIFF plus PDF. Original English labels, layouts, color
scales, thresholds and display extents were retained. Old scripts are not imported
or executed and remain unmodified.

Metadata manifests were built from existing source paths, STAC identities and
archived metrics. No missing measurements or missing data segments were invented.
The workflow starts from existing processed bands and archived Sentinel crops.

The existing record states that the vegetation indices were computed by an
independent comparison script. This package is a reconstructed reproducibility
workflow and does not establish direct product export from the production system.

This reorganized implementation was prepared with AI assistance. The rights
holder is responsible for checking scientific suitability, any manuscript AI
disclosure, source rights and the license before publishing. This notice grants
no license to the code or input imagery.
