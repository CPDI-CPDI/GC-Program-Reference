# gc-program-reference

A cross-year, cross-source **reference and concordance dataset** for Government of Canada program codes.

## Why this exists

Three separate GC governance regimes all touch "programs," but none of them talk to each other or persist identity across years:

- **Policy on Results (TBS)** — Core Responsibilities, Departmental Results Frameworks, Program Inventories
- **Government-wide Chart of Accounts (PSPC/Receiver General)** — the 5-character PROG financial code, unique only *within* a department, republished every fiscal year
- **GC InfoBase (TBS)** — financial + performance data joined by program, for public reporting

This project does **not** try to replace any of these. It aligns every program code currently published in the Chart of Accounts to a canonical department, keyed correctly (department + code + fiscal year, never code alone), and documents every place where the sources disagree.

## What's in `data/`

| File | Shape | Use it for |
|---|---|---|
| `program_reference.csv` | one row per fiscal year × department × code, with expenditures/FTE where InfoBase has actuals | joining, analysis, anything keyed by year |
| `program_code_by_year.csv` | one row per department × code, one title column per fiscal year | seeing at a glance which codes exist in which years and where titles changed |

A blank year in `program_code_by_year.csv` means the code wasn't published for that department that year. Where the alignment is genuinely ambiguous (OIC/OPC above all), see [`docs/pain-points.md`](docs/pain-points.md).

**Not built yet:** `program_concordance.csv` — the cross-year mapping of *different* codes that represent the same program (renames to a new code, splits, merges). See [`docs/methodology.md`](docs/methodology.md).

See [`docs/background.md`](docs/background.md) for the full governance context if you're new to this space, and [`docs/methodology.md`](docs/methodology.md) for how the concordance is built.

## Repository layout

```
resources/          raw pulls from upstream sources — byte-identical, never hand-edited, gitignored
data/                derived reference tables (the actual deliverable) + datapackage.json
src/gc_program_reference/
  ingest/            downloads raw source files into resources/
  transform/         normalizes + joins into data/ tables
  schema/            JSON Schema definitions for every output table
  validate/          data-quality checks run in CI
docs/                background, data dictionary, methodology, contribution guide
tests/               unit tests for transform + validation logic
.github/workflows/   CI (tests) + scheduled data refresh
```

## Quickstart

```bash
pip install -e ".[dev]"
python -m gc_program_reference.ingest.pull        # populate resources/
python -m gc_program_reference.transform.normalize # build data/program_reference.csv
python -m gc_program_reference.transform.crosswalk # build data/program_code_by_year.csv
python -m gc_program_reference.validate.checks     # run schema + integrity checks
```

## Status

Alignment table and year-by-year crosswalk: working, validated, FY2022-23 to FY2026-27. From 2026-27 PSPC publishes one bilingual file (`cp-pc-2627.csv`, no `-eng` suffix); the pipeline reads both naming styles. Cross-year concordance: not started. See [`docs/methodology.md`](docs/methodology.md).

## License

Code: MIT (see `LICENSE`). Derived data: see [`LICENSE-DATA.md`](LICENSE-DATA.md) — outputs are derivatives of Open Government Licence – Canada sources and inherit those terms; this repo does not relicense the underlying government data.
