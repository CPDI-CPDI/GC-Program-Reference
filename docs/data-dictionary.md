# Data dictionary

## `data/program_reference.csv`

One row per program, per department, per fiscal year.

| Column | Type | Description |
|---|---|---|
| `fiscal_year` | string | e.g. `2025-2026` |
| `department_id` | string | Canonical org ID from GCOrgName, not a free-text department name |
| `department_name_en` | string | English display name, resolved via GCOrgName concordance |
| `program_code` | string | 5-char PROG code (3 alpha + 2 numeric). Unique only combined with `department_id` + `fiscal_year` |
| `is_core_responsibility` | boolean | True if `program_code` ends in `00` |
| `core_responsibility_code` | string | The `XXX00` code this program rolls up to |
| `program_title_en` | string | As published in the source PROG list or InfoBase |
| `expenditures` | number, nullable | From InfoBase `rbpo_rppo_en.csv`, if matched |
| `fte` | number, nullable | From InfoBase `rbpo_rppo_en.csv`, if matched |
| `source_dataset` | string | Which upstream file this row was derived from |
| `source_url` | string | Direct URL to the source file |
| `retrieved_date` | date | When `resources/` was last pulled |
| `multi_org_split` | boolean | True when the source COA row covered multiple `gc_orgID`s (e.g. an ISED-led-but-distinct agency sharing one `Dept-specific` field). `expenditures`/`fte` are null on these rows rather than split or duplicated — see `docs/methodology.md` |

## `data/program_code_by_year.csv`

One row per `(program_code, department_id)`, one column per fiscal year. Built by `transform/crosswalk.py` from `program_reference.csv`. Lines up the **same code** across years; it does not claim a different code in a later year is the same program (that's `program_concordance.csv`).

| Column | Type | Description |
|---|---|---|
| `program_code` | string | PROG code (program or core responsibility) |
| `department_id` | string | Canonical `gc_orgID` from GCOrgName |
| `department_name_en` | string | GCOrgName harmonized English name |
| `is_core_responsibility` | boolean | True for core responsibility codes (incl. Internal Services `ISS00` / ECCC `ISS10`) |
| `core_responsibility_code` | string, nullable | Parent CR for program rows; null on CR rows |
| `YYYY-YYYY` (one per fiscal year) | string, nullable | Title published that year. **Blank = code not published for this department that year** |
| `first_fy`, `last_fy` | string | First and last fiscal year the code appears |
| `title_changed` | boolean | Code stayed the same but its published title changed at least once |

## `data/program_concordance.csv`

One row per proposed or confirmed cross-year relationship.

| Column | Type | Description |
|---|---|---|
| `from_fy`, `from_department_id`, `from_code` | string | Prior-year program identity |
| `to_fy`, `to_department_id`, `to_code` | string | Following-year program identity |
| `relationship_type` | enum | `continued`, `renamed`, `split_into`, `merged_from`, `discontinued`, `new` |
| `confidence` | float 0–1 | Similarity score for non-exact matches; `1.0` for exact code matches or confirmed overrides |
| `needs_review` | boolean | True until confirmed via `manual_overrides.csv` |
| `review_reason` | string, nullable | e.g. `paa_drf_transition`, `title_similarity_below_threshold` |
| `derivation_method` | enum | `exact_code_match`, `fuzzy_title_match`, `manual_override` |

## `data/program_org_link.csv`

Links programs to canonical department/org identity and, where available, to Service Inventory service IDs.

| Column | Type | Description |
|---|---|---|
| `fiscal_year`, `department_id`, `program_code` | string | Composite key matching `program_reference.csv` |
| `service_id` | string, nullable | GC Service Inventory ID, if the program delivers an identifiable public-facing service |

## `data/manual_overrides.csv`

Hand-maintained. See `docs/methodology.md`.

| Column | Type | Description |
|---|---|---|
| `from_fy`, `from_department_id`, `from_code`, `to_fy`, `to_department_id`, `to_code` | string | Identifies the concordance row being overridden |
| `relationship_type` | enum | Confirmed value, same enum as above |
| `reviewed_by` | string | Name or handle |
| `review_date` | date | |
| `note` | string, nullable | Free text justification |
