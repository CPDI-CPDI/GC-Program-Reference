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

**The code is only unique within a department.** `AAA01` in two different departments are unrelated programs. Any table using this code needs a composite key: `(fiscal_year, department_id, program_code)`.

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
