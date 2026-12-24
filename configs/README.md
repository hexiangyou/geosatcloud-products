# Experiment manifest schema 1.0

All paths are relative to --data-root. Absolute paths and parent traversal outside
that root are rejected. Manifest values are JSON data, never executable code.

- cases.water / cases.vegetation: the two fixed manuscript experiments.
- geology1.scene_id, date, level, visible_band, nir_band, visible, nir:
  scene identity, L4 level and two single-band co-registered GeoTIFF paths.
- sentinel2.level, date, visible_band, nir_band, offset, divisor, tiles:
  L2A identity and reflectance=(DN+offset)/divisor.
- tiles[].scene_id, stac, visible, nir, scl: STAC identity and the value/alpha
  crop paths. All crops in a case must have identical north-up EPSG:4326 grids.
- threshold: fixed manuscript threshold (water 0; vegetation 0.2).
- reference: archived indices, common mask (optional for vegetation), metrics
  JSON and original English PNG for optional verification.
- expected_manuscript: manuscript precision targets. Recall is expressed as a
  percentage here and as a fraction in calculated metrics.

These manifests describe existing experiments, not arbitrary sensor processing.
If adapting to another dataset, audit the spectral mapping, acquisition dates,
reflectance offset/scale, validity rules and reference expectations first.
STAC identity/date and filename band roles are checked, but the original Sentinel
crop-generation procedure and data redistribution permissions are not inferred.
