"""
Build data/program_code_by_year.csv from data/program_reference.csv.

One row per (program_code, department_id), one column per fiscal year
holding the program's published title that year. A blank year cell means
the code was not published for that department that year.

    program_code, department_id, department_name_en, is_core_responsibility,
    core_responsibility_code, 2022-2023, 2023-2024, ..., first_fy, last_fy,
    title_changed

This is a reshape of program_reference.csv, not a concordance: it lines up
the SAME code across years and does not claim that a different code in a
later year is the same program (that is program_concordance.csv's job).

Usage:
    python -m gc_program_reference.transform.crosswalk
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[3]
RESOURCES_DIR = BASE_DIR / "resources"
DATA_DIR = BASE_DIR / "data"

KEY = ["program_code", "department_id"]


def _department_names() -> pd.DataFrame | None:
    """gc_orgID -> harmonized English name from GCOrgName, if pulled."""
    path = RESOURCES_DIR / "gcorgname" / "gc_concordance.csv"
    if not path.exists():
        return None
    names = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    return names[["gc_orgID", "harmonized_name"]].rename(
        columns={"gc_orgID": "department_id", "harmonized_name": "department_name_en"}
    )


def build_crosswalk(ref: pd.DataFrame, names: pd.DataFrame | None = None) -> pd.DataFrame:
    """Pivot program_reference rows (long) into one row per code (wide)."""
    ref = ref.copy()
    ref["department_id"] = ref["department_id"].astype(str)
    fiscal_years = sorted(ref["fiscal_year"].unique())

    wide = ref.pivot(index=KEY, columns="fiscal_year", values="program_title_en")
    wide = wide.reindex(columns=fiscal_years)

    # Attributes from the most recent year the code appears in.
    latest = (
        ref.sort_values("fiscal_year")
        .groupby(KEY)
        .agg(
            is_core_responsibility=("is_core_responsibility", "last"),
            core_responsibility_code=("core_responsibility_code", "last"),
            first_fy=("fiscal_year", "min"),
            last_fy=("fiscal_year", "max"),
            title_changed=("program_title_en", lambda s: s.dropna().nunique() > 1),
        )
    )

    out = latest[["is_core_responsibility", "core_responsibility_code"]].join(wide)
    out = out.join(latest[["first_fy", "last_fy", "title_changed"]]).reset_index()

    if names is not None:
        out = out.merge(names, on="department_id", how="left")
    else:
        out["department_name_en"] = None

    leading = KEY + ["department_name_en", "is_core_responsibility", "core_responsibility_code"]
    trailing = ["first_fy", "last_fy", "title_changed"]
    out = out[leading + fiscal_years + trailing]

    # Departments together, core responsibility first, then its programs.
    out["_cr_sort"] = out["core_responsibility_code"].fillna(out["program_code"])
    out["_dept_sort"] = pd.to_numeric(out["department_id"], errors="coerce")
    out = out.sort_values(["_dept_sort", "_cr_sort", "is_core_responsibility", "program_code"],
                          ascending=[True, True, False, True])
    return out.drop(columns=["_cr_sort", "_dept_sort"]).reset_index(drop=True)


def main() -> None:
    ref = pd.read_csv(DATA_DIR / "program_reference.csv", dtype=str)
    ref["is_core_responsibility"] = ref["is_core_responsibility"].map(
        {"True": True, "False": False}
    )
    out = build_crosswalk(ref, _department_names())
    out_path = DATA_DIR / "program_code_by_year.csv"
    out.to_csv(out_path, index=False)

    years = [c for c in out.columns if c[:4].isdigit() and "-" in c]
    present_all = out[years].notna().all(axis=1).sum()
    print(f"Wrote {len(out)} codes x {len(years)} fiscal years to {out_path}")
    print(f"  present in every year: {present_all}")
    print(f"  title changed while code stayed the same: {int(out['title_changed'].sum())}")


if __name__ == "__main__":
    main()
