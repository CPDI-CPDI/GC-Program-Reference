# Background: how GC program codes work

## The three regimes

| Regime | Owner | Publishes | Cadence | Public? |
|---|---|---|---|---|
| Policy on Results — Core Responsibilities, Departmental Results Framework, Program Inventory | TBS Results Division | DRF, Program Inventory | Annual, approved by Secretary of TB | DRF & PI public; Performance Information Profiles (PIPs) **not public** |
| Government-wide Chart of Accounts — PROG codes | PSPC (Receiver General), approved by departments + TB | `cp-pc-{FY}-eng.csv` per fiscal year | Annual (Apr 1–Mar 31 FY) | Public, open.canada.ca |
| GC InfoBase | TBS | DP/DRR expenditure & performance CSVs, joined by program | Annual, updated through fiscal year | Public |

## PROG code format

5 characters: 3 alpha + 2 numeric.
- `ZZZ00` = a Core Responsibility (letters = dept-specific prefix, digits always `00`)
- `ZZZ01`–`ZZZ99` = an individual program under that Core Responsibility

**Exception, confirmed 2026-08: Internal Services codes are not purely numeric.** Every department reports Internal Services under core responsibility `ISS00`, broken into ten standard categories (Acquisition Management, Communications, Financial Management, HR Management, Information Management, IT, Legal, Materiel Management, Management and Oversight, Real Property Management — per the COA file's own Notes field). Nine of these use digits `ISS01`–`ISS09`. The tenth (Acquisition Management Services) uses **`ISS0Z`** — PSPC ran out of two-digit numeric slots and used a letter for the tenth category. This is confirmed present, identically, across every department in every fiscal year pulled so far — a deliberate PSPC convention, not a data error. `program_code`'s schema pattern accounts for this (`^[A-Z]{3}[0-9A-Z]{2}$`, not purely numeric).

**Separately, watch for `ISS10`/`ISS20`-style codes appearing in the `Prog-core-resp-code` column** (not `Prog-inv-code`) with no corresponding program breakdown — this is a different pattern from the standard `ISS00`+ten-categories structure above, seen so far for OIC/OPC's combined FAA Schedule I.1 entity (see `docs/pain-points.md` section 1).

**Confirmed 2026-08: not every department's Internal Services CR is `ISS00`.** Environment and Climate Change Canada (`gc_orgID 2237`) uses `ISS10` as its own Internal Services core responsibility, with the same nine-digits-plus-one-letter category breakdown (`ISS11`–`ISS19`, presumably `ISS1Z`) offset by ten. This is **not** the same phenomenon as OIC/OPC's shared-entity ambiguity above — it's simply a different starting block for the identical convention, department-specific rather than indicating any dual-identity question. Confirmed this is genuinely just ECCC's own idiosyncratic numbering, not a second combined-entity case, by checking `gc_concordance.csv` directly (`gc_orgID 2237` = ECCC on its own, `rg=7`, distinct from OIC/OPC's `2281`/`2282`).

**Also confirmed 2026-08: the Internal Services core-responsibility code doesn't always start at `ISS00`.** Environment and Climate Change Canada (`gc_orgID=2237`, `rg=7`) uses `ISS10` as its own Internal Services core responsibility, breaking down into `ISS11`–`ISS1Z` for the same ten categories every other department uses under `ISS00`/`ISS01`–`ISS0Z`. This is a different situation from the OIC/OPC case above — ECCC isn't a combined entity, it just uses a different base number for the identical convention. **Conclusion: `core_responsibility_code` should not be assumed to always end in `00`** — the schema no longer enforces this (see `program_reference.schema.json`); `is_core_responsibility` is the reliable field for identifying a CR-level row, not the code's suffix.

The code is only unique within a department. `AAA01` in two different departments are unrelated programs. Any table using this code needs a composite key: `(fiscal_year, department_id, program_code)`.

## PAA → DRF transition (~FY2018–19)

Before the Policy on Results, departments used the **Program Alignment Architecture (PAA)** — programs, sub-programs, sub-sub-programs, some of which existed only to satisfy reporting structure. The Policy on Results flattened this into one program layer per Core Responsibility. This means:

- Pre-2018 and post-2018 program identifiers are **structurally incompatible** — there is no clean automated join across the transition. Some departments continued using PAA-style PROG codes for FY2018–19 during the transition; check the specific year's COA notes.
- Any concordance table spanning this boundary needs to be flagged as low-confidence / manually reviewed, not computed.

## Why program-to-program identity breaks year over year

Departments restructure their Core Responsibilities and Program Inventories most years, with TBS approval. A program can be:
- **Continued** — same scope, code may or may not change
- **Renamed** — same scope, new title, code may change
- **Split** — one program becomes two or more
- **Merged** — two or more programs become one
- **Discontinued** — dropped entirely
- **New** — didn't exist in the prior year

None of the three source regimes publish this relationship. That's the gap this project fills.

## What's structurally excluded

**Performance Information Profiles (PIPs)** describe each program's outcomes, outputs, and indicators in more depth than the public DRF/PI — but the Policy on Results explicitly keeps these internal to TBS, not published. This dataset cannot and does not attempt to reconstruct PIP content; it only covers what's in the public PROG lists, InfoBase, and Program Inventory.

## Sources this project ingests

1. **GC InfoBase** — `rbpo_rppo_en.csv` (expenditures/FTE by program & org), `pipo_irpo_en.csv` (performance info by program & org), `dd-dd-iii.xlsx` (data dictionary)
2. **Chart of Accounts PROG codes** — `cp-pc-{FY}-eng.csv`, one file per fiscal year, from `donnees-data.tpsgc-pwgsc.gc.ca`
3. **GCOrgName** (sibling project, `github.com/CPDI-CPDI/GCOrgName`) — canonical org IDs and name concordance, since department identity has the same churn problem as program identity
4. **GC Service Inventory** — service-level identification & performance metrics, current + historical (2018–2023), useful for linking programs to the services they deliver

## Who to eventually engage

- **PSPC / Receiver General** — publisher of PROG codes; right audience for data-quality issues in the published CSVs, not for methodology questions
- **TBS Results Division** — policy owner of Core Responsibilities / Program Inventory structure; the right audience for the concordance methodology itself
- **GC data community** (GCcollab, open.canada.ca community, CDO's office) — realistic first audience; a documented, open concordance table is easier to engage with than a request to change an internal process
