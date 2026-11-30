# Methodology

## Pipeline stages

1. **Ingest** (`src/gc_program_reference/ingest/`) — downloads raw files from the four upstream sources, verbatim, into `resources/`. No transformation happens here. Files are named `resources/{source}/{original_filename}`, one subfolder per source.
2. **Normalize** (`src/gc_program_reference/transform/normalize.py`) — reads raw files, resolves department names to canonical IDs via GCOrgName's concordance, and produces `data/program_reference.csv`: one row per `(fiscal_year, department_id, program_code)`, with title, core_responsibility_code, source dataset, and retrieval date.
3. **Concordance** (`src/gc_program_reference/transform/concordance.py`) — compares consecutive fiscal years' `program_reference.csv` rows within the same department and proposes a relationship for each program:
   - Exact code match → `continued`
   - Code changed, title similarity above threshold → `renamed` (flagged `needs_review: true` until confirmed)
   - Program present in year N, absent in N+1, with no high-similarity match → `discontinued` (candidate)
   - Program absent in year N, present in N+1 → `new` (candidate)
   - Title similarity suggests one-to-many or many-to-one → `split_into` / `merged_from` (always flagged for manual review — this is not auto-confirmed)
   - The PAA→DRF boundary (FY2017–18 → FY2018–19) is never auto-matched; all rows crossing it are flagged `needs_review` with `reason: paa_drf_transition`
4. **Validate** (`src/gc_program_reference/validate/checks.py`) — schema conformance against `src/gc_program_reference/schema/*.schema.json`, composite-key uniqueness, referential integrity between `program_concordance.csv` and `program_reference.csv`, and a sanity check that each department's program set sums to a plausible share of departmental resourcing per InfoBase.

## What's automated vs. manually reviewed

Auto-confirmed: exact code+department match across adjacent years (`continued`).

Everything else — renames, splits, merges, the PAA/DRF boundary — is written to `data/program_concordance.csv` with `needs_review: true` and a `confidence` score, plus a corresponding GitHub issue opened by the scheduled refresh workflow. Nothing is silently guessed into "confirmed" status. The review queue is closed by editing `data/manual_overrides.csv` (see below), not by editing generated files directly.

## Manual overrides

`data/manual_overrides.csv` is the one hand-maintained file in the pipeline. Each row overrides a specific `(from_fy, from_dept, from_code, to_fy, to_dept, to_code)` concordance decision with a confirmed `relationship_type` and a `reviewed_by` / `review_date` / optional `note`. The normalize/concordance scripts apply these overrides last, after computing candidates, so re-running the pipeline never loses a confirmed human judgment call.

## Current status

- [x] Ingest stage for all sources
- [x] Normalize stage (department resolution via GCOrgName `rg` / `infobaseID`; every core responsibility and program code emitted)
- [x] Crosswalk stage (`transform/crosswalk.py` → `data/program_code_by_year.csv`, one column per fiscal year)
- [x] Validation suite (concordance checks report SKIP until that stage exists)
- [ ] Concordance candidate generation
- [ ] Manual override application
- [ ] Frictionless Data Package validation (`data/datapackage.json` is written by hand, not yet validated)

## Not in scope

- Reconstructing Performance Information Profile content (not publicly available — see `docs/background.md`)
- Sub-program / sub-sub-program detail from the pre-2018 PAA era, beyond what's needed to flag the transition boundary
