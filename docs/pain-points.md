# Alignment pain points

This documents where program-code and department-identity alignment across
GC data sources genuinely breaks down, why, and how this project resolves
(or deliberately doesn't resolve) each case. Written for someone deciding
whether to trust `data/program_reference.csv`, and for anyone at TBS/PSPC/
GCOrgName deciding whether these findings are worth acting on upstream.

## 1. OIC and OPC share one legal identity and two reporting identities

**The core problem:** the Office of the Information Commissioner (OIC) and
the Office of the Privacy Commissioner (OPC) are genuinely, simultaneously,
correctly both "one organization" and "two organizations," depending which
part of the Financial Administration Act you're looking at:

- Under **FAA Section 2 / Schedule I.1**, they're a single appropriation
  entity — one Chart of Accounts `rg` code (096), one line in Main/
  Supplementary Estimates, one line in Public Accounts.
- Under **FAA Schedule VI**, each is its own Agent of Parliament with its
  own accountability obligation — separate Departmental Plans, separate
  Departmental Results Reports, separate InfoBase reporting identity.

**How we found it:** `gc_concordance.csv` (GCOrgName) shows `gc_orgID`
2281 (OIC) and 2282 (OPC) sharing both `rg=96` (correct — the shared
Schedule I.1 appropriation entity) and `infobaseID=256`. That second
shared value is **not an error to correct** — `256` is TBS's *Inventory
of Federal Organizations and Interests* `org_id` for the combined entity
(confirmed via `ifoi_roif_en.csv`), and it's a legitimate answer to "what
is this pair's identity for appropriation/Estimates purposes." It's just
not the only correct answer: for Schedule VI reporting purposes, InfoBase
tracks them as two distinct organizations (`organization_id` 255 for OIC,
349 for OPC), and that's equally correct in its own context.

**What this project does about it:** excludes both organizations from
`program_reference.csv` entirely (see `src/gc_program_reference/ingest/
exclusions.py`), rather than picking one identity scheme as canonical.
Neither "collapse to one row" nor "always use two rows" is correct — it
depends on the question being asked (appropriation vs. accountability),
and this project doesn't have standing to make that call. This is
flagged as needing review, not a bug we can code around.

**What's a review item vs. not:** nothing here is a data-entry error to
patch. `rg=96` and `infobaseID=256` are both correct for the Schedule I.1
appropriation view; InfoBase's separate 255/349 are both correct for the
Schedule VI reporting view. The actual gap is structural: no single-valued
`gc_orgID`/`infobaseID` scheme can hold both correct answers at once. That's
worth a documented review item for whoever owns `gc_concordance.csv`'s
schema — e.g. whether it's worth splitting "appropriation grouping" from
"reporting identity" into two distinct fields — not a corrective PR
against existing values.

## 2. Machinery-of-government renames need explicit overrides, not fuzzy matching

Departments get renamed and restructured with some regularity (Office of
Infrastructure of Canada → Housing, Infrastructure and Communities Canada;
Department of Industry → Innovation, Science and Economic Development
Canada). Older COA fiscal years use the old `rg` code; `gc_concordance.csv`
often only has the successor's *current* `rg`, not the historical one.

**What this project does about it:** a small, explicit, commented override
table (`MOG_SUCCESSOR_RG_OVERRIDES` in `normalize.py`) mapping old `rg`
codes directly to the successor's current `gc_orgID`, each with a plain-
language note explaining the rename. Deliberately not fuzzy title-matching
— every case here was confirmed by hand against real data before being
added, per the project's general "raise, don't guess" principle.

**Caveat:** this table is necessarily incomplete — it only covers renames
we happened to hit while resolving the specific fiscal years currently in
`resources/coa/`. Adding older fiscal years later will likely surface more.

## 3. One COA field can legitimately name two different organizations

Some `Dept-specific_Particulier-au-min_eng` values are composite strings,
e.g. `"- 033 - Industry (Department of); - 200 - Federal Economic
Development Agency for Northern Ontario"`. This isn't a formatting error —
FedNor is genuinely ISED-led but administratively distinct, with its own
`gc_orgID` and `rg` in GCOrgName's concordance table. The COA simply
reports them under one combined `Dept-specific` field in at least one
fiscal year's file.

**What this project does about it:** parses every rg code out of a
composite field (not just the first), resolves each independently, and if
they resolve to genuinely different `gc_orgID`s, writes one
`program_reference.csv` row per organization — with `multi_org_split:
true` and `expenditures`/`fte` set to null on both rows, since the source
COA row doesn't specify how to split the underlying dollar figures between
the two organizations. Duplicating the figure onto both rows was
considered and rejected, since it would silently inflate any downstream
sum-of-department-expenditures check.

## 4. "Administered Activities" and central-agency pass-through codes aren't real departments

Some `rg` codes represent accounting mechanisms, not delivery
organizations:
- `122`/`038` ("... (Administered Activities)") are administrative
  variants of CRA (`130`) and CBSA (`085`) respectively — aliased directly
  to the base department's `rg`.
- `097` (Receiver General), `087` (Public Service Superannuation), and
  `079` (Payroll System General Ledger) are central-agency appropriation
  mechanisms with no program inventory of their own — mapped to PSPC
  (`gc_orgID=2236`) as a pragmatic default. Worth revisiting if these ever
  need to be distinguished from PSPC's own actual programs.

## 5. GC InfoBase publishes the same file under two dataset pages, only one kept current

Initially found stale: the InfoBase resource this project first pulled
(`rbpo_rppo_en.csv`, "Expenditures and Full Time Equivalents by Program
and by Organization", under dataset `b15ee8d7-2ac0-4656-8330-6c60d085cda8`)
had a `last_modified` date of **2021-10-28** per its own CKAN resource
metadata — actuals stopped four fiscal years before our COA range begins.

**Resolved 2026-08:** the same underlying file is also published under
TBS's master "GC InfoBase - Open Datasets" hub page (dataset
`a35cf382-690c-4221-a971-cf0fd189a46f`, resource
`64774bc1-c90a-4ae2-a3ac-d9b50673a895`), and *that* copy is actively kept
current — last updated 2026-06-05. `sources.py` now pulls from the hub
copy. Worth remembering this pattern generally: TBS/PSPC sometimes
maintain the same file under more than one dataset page with different
update cadences — a stale-looking resource is worth checking for a
newer sibling before concluding the data simply isn't published.

The refreshed resource also has a different fiscal-year column
(`fy_ef`, a bilingual-export artifact) already formatted as `"YYYY-YYYY"`,
removing the need for the integer-to-fiscal-year conversion the old file
required — a genuine simplification, not just a data fix (see
`normalize.py`).

**Result:** expenditure/FTE match rate is **~92% for every completed
fiscal year** (FY2022-23 through FY2024-25). FY2025-26 shows **0%
match**, which is expected, not a defect — it's the current,
still-in-progress fiscal year, and DRR actuals don't exist for a fiscal
year that hasn't ended yet. The blended overall match rate (~70%) is an
artifact of averaging across one incomplete year; the per-year numbers
are the ones that matter.

**Also:** InfoBase writes a bare `.` for "not available" in some spending cells (25 as of the June 2026 refresh). `normalize.py` treats it as null; left alone, one `.` turns the whole column into text.

## Summary: what "aligned" means for this dataset, honestly

`program_reference.csv` gives a correct `(fiscal_year, department_id,
program_code)` identity for every program code currently published in the
Chart of Accounts, with every ambiguous case in sections 1-4 above resolved
by an explicit, documented, evidence-backed decision rather than a guess,
and with real expenditure/FTE data joined in for every completed fiscal
year (~92% match rate, section 5) — financials are only absent where a
fiscal year genuinely hasn't finished yet. That's the honest scope of
"aligned" as of this writing.
