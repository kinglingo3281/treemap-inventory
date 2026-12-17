# A walking pass for streets with poor visibility

## Decision

Start with the least expensive baseline experiment. Measure trunks from the sidewalk, then compare with the usual field workflow. Try an instrumented cart only after measuring how much time is spent carrying equipment versus interpreting imagery and correcting locations.

The target is fewer missed trees and less office reconciliation per accepted inventory record. A professional reviewer retains responsibility for identification, diameter, condition, priority and risk. Existing field software remains the system of record.

[An urban forestry proposal for Providence](https://www.providencecity.com/media/15036#page=11) describes a GPS-enabled tablet, diameter tape and GIS delivery. Existing field platforms support field forms, GIS layers and inspections. A useful first integration is a reviewed data layer with an agreed field mapping. No private API access or partnership is assumed.

## Field convention

Choose an accessible straight reference line between two repeatable features A and B. Use a new block code at a bend. Record horizontal distance from A along the line and perpendicular distance from that line to the stem centre. Face from A toward B even when walking back. Positive offset is left. Use a measured baseline, not footsteps or the phone position. Keep obstructed stations as revisit records. Confirm both sides and mark unresolved gaps. The sheet has no autosave. Save each block separately.

A short anonymous observation ID is unique within a sheet. The nearby flag uses distance between observations in that local frame. It deliberately keeps both sightings. Separate passes need distinct IDs in a shared sheet. Never combine independent coordinate frames by proximity alone.

## Optional map registration

A reviewer may add a `control` object to the input JSON. The values below are synthetic for testing the conversion only. Use a locally appropriate projected CRS with metre units, surveyed or otherwise verified endpoint coordinates in easting/northing order, and an independently measured interior check. Do not copy these coordinates into real work.

```json
{
  "epsg": 32618,
  "start_en": [500000, 4200000],
  "end_en": [500000, 4200040],
  "checks": [{"local": [20, 2], "en": [499998, 4200020]}],
  "tolerance_m": 0.25
}
```

The transformation rotates and translates measured offsets without adjusting scale. Use short horizontal runs where grid-to-ground differences are negligible for the project. A failed length check, absent independent check or excessive checkpoint residual suppresses all geographic output. A common shift shared by the controls and checks can still pass. Independently verify datum, units, reference source, capture date and rights. The software cannot verify independence or detect every systematic error.

Run `python scripts/walk.py block.json > report.json`. Only reports marked `candidate_review` contain a GeoJSON FeatureCollection in `candidates`. Keep the complete report with the review layer. Blocked views have no point. Accuracy remains null. Record the actual method and preserve receiver metadata separately where available, following the [Field Maps data collection guidance](https://doc.arcgis.com/en/field-maps/11.5/prepare-maps/high-accuracy-data-collection.htm). Confirm the customer's coordinate system, asset IDs, offset policy and import schema before delivery.

## Pilot design

1. Agree on scope first. Define a counted stem, multistem trees, ownership boundary, acceptable positional statistic, completeness and revisit policy. [San Diego's specification](https://www.sandiego.gov/sites/default/files/2024-09/10090034-24-c-lot-a.pdf#page=19) illustrates a sub-metre requirement. Other contracts may differ.
2. Select three permitted blocks with open sky, heavy canopy and parked vehicles or tall buildings. Aim for 30–50 eligible stems on each. Include close pairs and gaps. Keep photographs and addresses outside the development repository.
3. Have an independent crew document the reference census, stem centres and uncertainty. Keep reference stems out of registration. Use distinct checkpoints spaced along each run. If reference accuracy is unknown, report completeness and time only.
4. Compare the existing tablet method with walking offsets on the same blocks. Alternate which method goes first and blind reviewers to reference answers. Track setup, capture, retries, review and export minutes separately. Record measured setup and equipment costs.
5. Match one-to-one with field adjudication. Report missed stems, extra records, duplicate rate, unresolved gaps, median and 95th percentile horizontal error, maximum error, share inside tolerance and minutes per accepted stem by block. Report unmapped observations separately to avoid flattering error rates.
6. Move forward only if agreed accuracy and completeness hold while total labour falls. Re-measure failures with better control, a survey instrument or an approved receiver. If setup time consumes the benefit, test automated capture before adding hardware.

## Why check absolute position separately?

[Roberts et al.](https://digitalcommons.usf.edu/geo_facpub/2267/) studied street-level photogrammetry over short street segments. The reported coordinate spread is not a guarantee for a smartphone. [Mobile laser scanning research](https://doi.org/10.1016/j.srs.2024.100121) found strong relative precision could coexist with poor georeferencing. Local geometry from visual tracking can drift. Repeated landmarks, loop closure and independent spatial checks address different errors. A capture route that looks consistent on screen can still be displaced on the city map.
