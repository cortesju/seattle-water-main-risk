# Seattle Water Main Risk Modeling Tool

ArcGIS Pro Python toolbox that computes a composite risk score for water main segments using pipe age and diameter, ranks all segments, and flags the top 1% highest-risk pipes.

## Problem

Water utilities maintain thousands of pipe segments with varying installation dates, diameters, and burial depths. Identifying which segments are most likely to fail requires a reproducible, data-driven scoring method that can run directly inside ArcGIS Pro on any water main dataset.

## What it does

The tool reads an existing water main feature class and adds six new fields:

| Field | Description |
|---|---|
| `PIPE_AGE` | Years since installation (current year − install year) |
| `DIAMETER_MM` | Outside diameter converted to millimeters |
| `DEPTH_M` | Burial depth converted to meters (optional) |
| `SIMPLE_RISK` | Normalized risk score 0–1 (older + smaller diameter = higher risk) |
| `RISK_RANK` | Rank among all segments (1 = highest risk) |
| `TOP1PCT` | Flag: 1 if segment is in the top 1% by risk score |

Risk score formula: `age / diameter_mm`, normalized to 0–1 across all segments. Segments with missing install year or diameter are assigned a risk of 0 and ranked last.

## Tech stack

- Python, ArcPy
- ArcGIS Pro Python toolbox (`.pyt`)
- Input data: Seattle Public Utilities water mains (SPU open data)

## Data

The tool was developed and tested on SPU water main data for the Seattle area:
- [`SPU_Water_Mains_and_Services`](https://data-seattlecitygis.opendata.arcgis.com/) — public open data, not included in this repo due to file size
- Required fields: installation year, outside diameter; optional: burial depth

## Usage

1. Clone or download this repo.
2. In ArcGIS Pro, open the Catalog pane → right-click the project → Add Toolbox → select `WaterMainRiskTools.pyt`.
3. Open **Water Main Risk Tools → Compute Simple Risk (Age & Diameter)**.
4. Set parameters: input feature class, installation year field, diameter field, optional depth field.
5. Run. The tool adds/updates the six output fields in place.

## Files

| File | Description |
|---|---|
| `WaterMainRiskTools.pyt` | ArcGIS Pro Python toolbox (single tool: Compute Simple Risk) |

## Notes

- The tool assumes diameter values under 200 are in inches and converts to mm; values ≥ 200 are treated as already in mm.
- Depth values are assumed to be in feet and converted to meters.
- Running the tool multiple times on the same feature class overwrites the output fields cleanly.
