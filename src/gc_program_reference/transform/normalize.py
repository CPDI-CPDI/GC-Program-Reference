"""
Build data/program_reference.csv from resources/.

Reads the PROG code CSVs (per fiscal year) and InfoBase's rbpo_rppo_en.csv /
pipo_irpo_en.csv, resolves department names to canonical IDs via GCOrgName's
gc_concordance.csv, and writes one row per (fiscal_year, department_id,
program_code) as defined in docs/data-dictionary.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from gc_program_reference.ingest.exclusions import (
    KNOWN_EXCLUSIONS,
    ExcludedOrganizationError,
)

BASE_DIR = Path(__file__).resolve().parents[3]
RESOURCES_DIR = BASE_DIR / "resources"
DATA_DIR = BASE_DIR / "data"


class UnresolvedDepartmentError(Exception):
    """Raised when a raw department value can't be resolved to a gc_orgID
    and isn't a known, documented exclusion. This should be rare after the
    override tables below are applied -- if you're hitting this, run
    docs/investigations/department-resolution-2026-08.md's check script
    again to see if it's a new gap."""


# --- MoG successor overrides -------------------------------------------
# These map an OLD rg code directly to the successor's gc_orgID -- NOT to
# another rg code, since the successor's own current rg (e.g. HICC's is
# 242) is unrelated to the old one. Skip the concordance rg lookup
# entirely for these; see _resolve_single_rg() below.
MOG_SUCCESSOR_RG_OVERRIDES: dict[int, str] = {
    142: "2269",  # Office of Infrastructure of Canada -> Housing,
                  # Infrastructure and Communities Canada (HICC). Only
                  # fires for older fiscal years' COA files still using
                  # rg=142 -- FY2025-26 onward likely uses HICC's own
                  # current rg=242, which resolves directly with no
                  # override needed.
}

# --- Administered Activities aliasing -----------------------------------
# COA sometimes reports a base department's "Administered Activities" under
# a separate rg code. These aren't distinct organizations -- alias to the
# base department's rg before the gc_orgID lookup.
ADMINISTERED_ACTIVITY_RG_ALIASES: dict[int, int] = {
    122: 130,  # CRA (Administered Activities) -> CRA
    38: 85,    # CBSA (Administered Activities) -> CBSA
}

# --- Central agency pass-throughs ----------------------------------------
# These rg codes represent central-agency administrative/appropriation
# mechanisms, not delivery departments with their own program inventories.
# Mapping to PSPC for now -- see docs/background.md for caveats on this
# decision if it needs revisiting later.
# PSPC confirmed gc_orgID=2236 (its own rg=127, distinct from all three
# codes below). These map directly to a gc_orgID, same as
# MOG_SUCCESSOR_RG_OVERRIDES -- not another rg code to look up.
CENTRAL_AGENCY_RG_TO_PSPC: dict[int, str] = {
    97: "2236",  # Receiver General
    87: "2236",  # Public Service Superannuation
    79: "2236",  # Payroll System General Ledger
}


def _parse_rg_codes(dept_specific_field: str) -> list[int]:
    """Extract the rg code at the start of each entry in a Dept-specific field.

    Entries are separated by ";". Each starts with an optional "-", then the
    rg code, then a separator, which is " - " up to 2025-26 and "," from
    2026-27:
      "001 - Agriculture and Agri-Food (Department of)"       (to 2025-26)
      "001, Department of Agriculture and Agri-Food"          (2026-27 on)
      "- 033 - Industry (Department of); - 200 - FedNor"      (composite)
    Only the number leading each entry counts, so digits inside a name
    can't be mistaken for a code.
    """
    return [
        int(m)
        for m in re.findall(r"(?:^|;)\s*-?\s*(\d+)\s*[-,]", dept_specific_field)
    ]


def _resolve_single_rg(rg: int, concordance: pd.DataFrame) -> str:
    """Resolve one rg code to a gc_orgID, applying overrides in order:
    1. MOG_SUCCESSOR_RG_OVERRIDES / CENTRAL_AGENCY_RG_TO_PSPC -- these map
       directly to a gc_orgID, so return immediately, skipping the
       concordance rg lookup entirely (that rg code may not even exist in
       gc_concordance.csv for the successor/central-agency case).
    2. ADMINISTERED_ACTIVITY_RG_ALIASES -- these map rg-to-rg, so the
       aliased value still needs the normal concordance lookup below.
    3. No override -- look up the rg as given.
    """
    if rg in MOG_SUCCESSOR_RG_OVERRIDES:
        return MOG_SUCCESSOR_RG_OVERRIDES[rg]
    if rg in CENTRAL_AGENCY_RG_TO_PSPC:
        return CENTRAL_AGENCY_RG_TO_PSPC[rg]

    rg = ADMINISTERED_ACTIVITY_RG_ALIASES.get(rg, rg)
    match = concordance.loc[concordance["rg"] == rg, "gc_orgID"]
    if match.empty:
        raise UnresolvedDepartmentError(f"rg={rg} not found in gc_concordance.csv")
    return str(match.iloc[0])


def resolve_department_id_from_coa(dept_specific_field: str, concordance: pd.DataFrame) -> list[str]:
    """Resolve a COA Dept-specific_Particulier-au-min_eng value to one or
    more canonical gc_orgIDs, via rg.

    Returns a list because a composite field can legitimately resolve to
    multiple distinct organizations (e.g. "033 - Industry (Department of);
    200 - FedNor" -> ISED gc_orgID=2231 AND FedNor gc_orgID=2299 -- FedNor
    is ISED-led but administratively distinct, confirmed 2026-08). Callers
    (load_prog_codes) must write one program_reference.csv row per returned
    gc_orgID, with expenditures/fte set to null on every row in that case
    -- the source COA row doesn't split financials per organization, and
    duplicating the same dollar figure onto each row would silently corrupt
    any downstream sum-of-department-expenditures validation (see
    docs/methodology.md Phase 5). Set a `multi_org_split: true` flag on
    these rows rather than guessing an allocation.

    Raises ExcludedOrganizationError for known exclusions (see
    exclusions.py) and UnresolvedDepartmentError for genuine gaps.
    """
    rg_codes = _parse_rg_codes(dept_specific_field)
    if not rg_codes:
        raise UnresolvedDepartmentError(
            f"No rg code found in Dept-specific field: {dept_specific_field!r}"
        )

    resolved_org_ids: list[str] = []
    for rg in rg_codes:
        org_id = _resolve_single_rg(rg, concordance)
        for key in (("gc_orgID", org_id), ("gc_orgID", int(org_id))):
            if key in KNOWN_EXCLUSIONS:
                raise ExcludedOrganizationError(KNOWN_EXCLUSIONS[key])
        if org_id not in resolved_org_ids:
            resolved_org_ids.append(org_id)

    return resolved_org_ids


# InfoBase organization_ids that are known to belong to an excluded org,
# but can't be reached via the normal infobaseID lookup because
# gc_concordance.csv's infobaseID column correctly holds the shared
# Schedule I.1 appropriation identity (256) for this pair, not their
# separate Schedule VI reporting identities. Both values are correct
# for their own context -- see KNOWN_EXCLUSIONS in exclusions.py and
# docs/pain-points.md section 1 for the full explanation.
KNOWN_INFOBASE_ID_EXCLUSIONS: dict[int, tuple[str, int]] = {
    255: ("gc_orgID", 2281),  # Office of the Information Commissioner
    349: ("gc_orgID", 2282),  # Office of the Privacy Commissioner
}


def resolve_department_id_from_infobase(organization_id: int, concordance: pd.DataFrame) -> str:
    """Resolve an InfoBase organization_id to a canonical gc_orgID, via
    infobaseID. Raises ExcludedOrganizationError for known exclusions and
    UnresolvedDepartmentError otherwise."""
    if organization_id in KNOWN_INFOBASE_ID_EXCLUSIONS:
        key = KNOWN_INFOBASE_ID_EXCLUSIONS[organization_id]
        raise ExcludedOrganizationError(KNOWN_EXCLUSIONS[key])

    match = concordance.loc[concordance["infobaseID"] == organization_id, "gc_orgID"]
    if match.empty:
        raise UnresolvedDepartmentError(
            f"organization_id={organization_id} not found in gc_concordance.csv infobaseID column"
        )
    org_id = str(match.iloc[0])
    for key in (("gc_orgID", org_id), ("gc_orgID", int(org_id))):
        if key in KNOWN_EXCLUSIONS:
            raise ExcludedOrganizationError(KNOWN_EXCLUSIONS[key])
    return org_id


def _fy_to_coa_suffix(fiscal_year: str) -> str:
    """'2025-2026' -> '2526', matching cp-pc-{suffix}[-eng].csv naming."""
    start, end = fiscal_year.split("-")
    return start[-2:] + end[-2:]


COA_COLUMNS = {
    "dept": "Dept-specific_Particulier-au-min_eng",
    "cr_code": "Prog-core-resp-code_Code-prog-resp-essent",
    "cr_name": "Prog-core-resp-name_Nom-prog-resp-essent_eng",
    "prog_code": "Prog-inv-code_Code-rep-prog",
    "prog_name": "Prog-inv-name_Nom-rep-prog_eng",
}


def _coa_path(fiscal_year: str) -> Path:
    """Find the COA program code file for a fiscal year.

    Up to 2025-26 PSPC published English-only cp-pc-{suffix}-eng.csv. From
    2026-27 it publishes one bilingual cp-pc-{suffix}.csv. Prefer the
    English file when both exist.
    """
    suffix = _fy_to_coa_suffix(fiscal_year)
    for name in (f"cp-pc-{suffix}-eng.csv", f"cp-pc-{suffix}.csv"):
        path = RESOURCES_DIR / "coa" / name
        if path.exists():
            return path
    raise FileNotFoundError(f"No COA file for {fiscal_year} in {RESOURCES_DIR / 'coa'}")


def _read_coa(csv_path: Path) -> pd.DataFrame:
    """Read a COA file, tolerating a BOM or Windows-1252 encoding, and fail
    clearly if PSPC has renamed a column we depend on."""
    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str)
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, encoding="cp1252", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in COA_COLUMNS.values() if c not in df.columns]
    if missing:
        raise KeyError(
            f"{csv_path.name} is missing expected columns {missing}. "
            f"Columns found: {list(df.columns)}. Update COA_COLUMNS in "
            f"normalize.py to match the new layout."
        )
    return df


def load_prog_codes(fiscal_year: str, concordance: pd.DataFrame) -> list[dict]:
    """Parse resources/coa/cp-pc-{FY}[-eng].csv into program_reference rows
    (without expenditures/fte -- populated later by the InfoBase join).

    Emits two kinds of rows, each once per resolved gc_orgID (usually one;
    see resolve_department_id_from_coa's multi-org case):
      - a core responsibility row for every distinct Prog-core-resp-code
        (is_core_responsibility=True, core_responsibility_code=None), titled
        with the CR name. Includes Internal Services (ISS00, ECCC's ISS10).
      - a program row for every non-blank Prog-inv-code
        (is_core_responsibility=False, core_responsibility_code=its CR).
    COA rows with a blank Prog-inv-code contribute only their CR row.
    """
    csv_path = _coa_path(fiscal_year)
    df = _read_coa(csv_path)
    dept_col = COA_COLUMNS["dept"]
    cr_code_col = COA_COLUMNS["cr_code"]
    cr_name_col = COA_COLUMNS["cr_name"]
    prog_code_col = COA_COLUMNS["prog_code"]
    prog_name_col = COA_COLUMNS["prog_name"]

    source_url = None
    retrieved_date = None
    manifest_path = RESOURCES_DIR / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        for entry in manifest["sources"]:
            if entry["filename"] == csv_path.name:
                source_url = entry["url"]
                retrieved_date = manifest["retrieved_at"][:10]
                break

    rows = []
    skipped_excluded = 0
    seen_cr: set[tuple[str, str]] = set()  # (gc_org_id, cr_code) already emitted

    def _row(gc_org_id, code, title, is_cr, cr_code, multi):
        return {
            "fiscal_year": fiscal_year,
            "department_id": gc_org_id,
            "program_code": code,
            "is_core_responsibility": is_cr,
            "core_responsibility_code": cr_code,
            "program_title_en": title,
            "expenditures": None,
            "fte": None,
            "source_dataset": "coa_programs",
            "source_url": source_url,
            "retrieved_date": retrieved_date,
            "multi_org_split": multi,
        }

    for _, row in df.iterrows():
        dept_field = row.get(dept_col)
        if pd.isna(dept_field):
            continue

        try:
            gc_org_ids = resolve_department_id_from_coa(dept_field, concordance)
        except ExcludedOrganizationError:
            skipped_excluded += 1
            continue

        multi_org_split = len(gc_org_ids) > 1

        cr_raw = row.get(cr_code_col)
        cr_code = str(cr_raw).strip() if pd.notna(cr_raw) and str(cr_raw).strip() else None
        prog_raw = row.get(prog_code_col)
        prog_code = (
            str(prog_raw).strip() if pd.notna(prog_raw) and str(prog_raw).strip() else None
        )

        for gc_org_id in gc_org_ids:
            # Every core responsibility gets its own row, once per department
            # per year. The COA repeats the CR on every one of its program
            # rows, so dedupe here. Anything in the CR column is a CR, even
            # when it doesn't end in "00" (e.g. ECCC's ISS10).
            if cr_code and (gc_org_id, cr_code) not in seen_cr:
                seen_cr.add((gc_org_id, cr_code))
                cr_title = str(row.get(cr_name_col, "")).strip()
                rows.append(_row(gc_org_id, cr_code, cr_title, True, None, multi_org_split))

            if prog_code:
                prog_title = str(row.get(prog_name_col, "")).strip()
                rows.append(
                    _row(gc_org_id, prog_code, prog_title, False, cr_code, multi_org_split)
                )

    print(
        f"[{fiscal_year}] parsed {len(rows)} program_reference rows, "
        f"skipped {skipped_excluded} excluded-org rows"
    )
    return rows


def build_program_reference() -> None:
    """Entry point: writes data/program_reference.csv.

    Runs load_prog_codes() for every COA fiscal year present in
    resources/coa/, joins InfoBase's actual_spending/actual_ftes onto
    matching (fiscal_year, department_id, program_code) rows, and writes
    the result.
    """
    concordance = pd.read_csv(RESOURCES_DIR / "gcorgname" / "gc_concordance.csv")

    coa_dir = RESOURCES_DIR / "coa"
    # cp-pc-2526-eng.csv and cp-pc-2627.csv both -> suffix at index 2.
    # French-only files (-fra) are never pulled, but skip them if present.
    fiscal_years = sorted({
        f"20{p.stem.split('-')[2][:2]}-20{p.stem.split('-')[2][2:]}"
        for p in coa_dir.glob("cp-pc-*.csv")
        if not p.stem.endswith("-fra")
    })

    all_rows: list[dict] = []
    for fy in fiscal_years:
        all_rows.extend(load_prog_codes(fy, concordance))

    ref_df = pd.DataFrame(all_rows)

    # --- InfoBase join for expenditures / fte ---
    infobase_path = RESOURCES_DIR / "infobase" / "rbpo_rppo_en.csv"
    ib = pd.read_csv(infobase_path)
    # As of the 2026-06-05 refresh of this resource (see docs/background.md),
    # the fiscal-year column is named "fy_ef" (bilingual-export artifact --
    # "fy" English / "ef" "exercice financier" French) and is already
    # formatted as "YYYY-YYYY", matching our fiscal_year format directly.
    # No integer-to-fiscal-year conversion needed (the old rbpo_rppo_en.csv
    # this replaced used a bare "year" integer column instead -- see git
    # history / docs/pain-points.md if that older format resurfaces).
    ib["fiscal_year"] = ib["fy_ef"]
    # InfoBase writes a bare "." for "not available" in some spending cells
    # (25 rows as of the 2026-06-05 refresh). Left as-is, one "." turns the
    # whole column into text and fails the numeric schema. Treat it as null.
    for col in ("actual_spending", "actual_ftes"):
        ib[col] = pd.to_numeric(ib[col].replace(".", None), errors="coerce")

    ib_resolved_org = {}
    matched, unresolved, excluded = 0, 0, 0
    for org_id_raw in ib["organization_id"].unique():
        try:
            ib_resolved_org[org_id_raw] = resolve_department_id_from_infobase(
                org_id_raw, concordance
            )
            matched += 1
        except ExcludedOrganizationError:
            excluded += 1
            continue
        except UnresolvedDepartmentError:
            unresolved += 1
            continue
    print(
        f"InfoBase org resolution: {matched} matched, {excluded} excluded, "
        f"{unresolved} unresolved (unresolved rows won't get expenditure data)"
    )

    ib["department_id"] = ib["organization_id"].map(ib_resolved_org)
    ib_indexed = ib.dropna(subset=["department_id"]).set_index(
        ["fiscal_year", "department_id", "program_id"]
    )

    def _lookup_expenditure(row, col):
        key = (row["fiscal_year"], row["department_id"], row["program_code"])
        if key in ib_indexed.index:
            val = ib_indexed.loc[key, col]
            if isinstance(val, pd.Series):  # duplicate key, take first
                val = val.iloc[0]
            return val
        return None

    ref_df["expenditures"] = ref_df.apply(
        lambda r: _lookup_expenditure(r, "actual_spending"), axis=1
    )
    ref_df["fte"] = ref_df.apply(lambda r: _lookup_expenditure(r, "actual_ftes"), axis=1)

    # multi_org_split rows never get financials, regardless of any match above
    ref_df.loc[ref_df["multi_org_split"], ["expenditures", "fte"]] = None

    DATA_DIR.mkdir(exist_ok=True)
    out_path = DATA_DIR / "program_reference.csv"
    ref_df.to_csv(out_path, index=False)

    # Core responsibility rows never match: InfoBase reports spending by
    # program, not by CR. Measure the match rate on program rows only, per
    # fiscal year, so an in-progress year (no actuals yet) is visible as such
    # instead of dragging down one blended number.
    programs = ref_df[~ref_df["is_core_responsibility"].astype(bool)]
    print(f"\nWrote {len(ref_df)} rows to {out_path}")
    print("InfoBase expenditure match rate (program rows, by fiscal year):")
    for fy, rate in programs.groupby("fiscal_year")["expenditures"].apply(
        lambda s: s.notna().mean() * 100
    ).items():
        print(f"  {fy}: {rate:.1f}%")


if __name__ == "__main__":
    build_program_reference()
