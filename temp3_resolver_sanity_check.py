"""
Run the ACTUAL resolver functions from normalize.py (not a standalone
regex like temp.py was) against every real row in every COA fiscal-year
file and InfoBase, to confirm the override tables are complete before
writing load_prog_codes / build_program_reference.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")

from gc_program_reference.ingest.exclusions import ExcludedOrganizationError
from gc_program_reference.transform.normalize import (
    UnresolvedDepartmentError,
    resolve_department_id_from_coa,
    resolve_department_id_from_infobase,
)

RESOURCES = Path("resources")
concordance = pd.read_csv(RESOURCES / "gcorgname" / "gc_concordance.csv")

rows = []

# --- COA files ---
coa_dir = RESOURCES / "coa"
for csv_path in sorted(coa_dir.glob("cp-pc-*-eng.csv")):
    df = pd.read_csv(csv_path)
    dept_col = "Dept-specific_Particulier-au-min_eng"
    for raw_value in df[dept_col].dropna().unique():
        try:
            org_ids = resolve_department_id_from_coa(raw_value, concordance)
            rows.append({
                "source_file": csv_path.name, "source": "coa", "raw_value": raw_value,
                "status": "OK" if len(org_ids) == 1 else "OK_MULTI_ORG",
                "resolved": org_ids, "error": None,
            })
        except ExcludedOrganizationError as e:
            rows.append({
                "source_file": csv_path.name, "source": "coa", "raw_value": raw_value,
                "status": "EXCLUDED", "resolved": None, "error": str(e)[:80],
            })
        except UnresolvedDepartmentError as e:
            rows.append({
                "source_file": csv_path.name, "source": "coa", "raw_value": raw_value,
                "status": "UNRESOLVED", "resolved": None, "error": str(e)[:80],
            })
        except NotImplementedError as e:
            rows.append({
                "source_file": csv_path.name, "source": "coa", "raw_value": raw_value,
                "status": "MISSING_OVERRIDE", "resolved": None, "error": str(e)[:80],
            })

# --- InfoBase file ---
infobase_path = RESOURCES / "infobase" / "rbpo_rppo_en.csv"
df_ib = pd.read_csv(infobase_path)
for org_id_raw, org_name in df_ib[["organization_id", "organization"]].drop_duplicates().itertuples(index=False):
    try:
        resolved = resolve_department_id_from_infobase(org_id_raw, concordance)
        rows.append({
            "source_file": infobase_path.name, "source": "infobase",
            "raw_value": f"{org_id_raw} ({org_name})", "status": "OK",
            "resolved": resolved, "error": None,
        })
    except ExcludedOrganizationError as e:
        rows.append({
            "source_file": infobase_path.name, "source": "infobase",
            "raw_value": f"{org_id_raw} ({org_name})", "status": "EXCLUDED",
            "resolved": None, "error": str(e)[:80],
        })
    except UnresolvedDepartmentError as e:
        rows.append({
            "source_file": infobase_path.name, "source": "infobase",
            "raw_value": f"{org_id_raw} ({org_name})", "status": "UNRESOLVED",
            "resolved": None, "error": str(e)[:80],
        })

out = pd.DataFrame(rows)
out.to_csv("resolver_sanity_check.csv", index=False)

print(f"Total rows checked: {len(out)}")
print(out["status"].value_counts())
print()
for status in ["UNRESOLVED", "MISSING_OVERRIDE", "OK_MULTI_ORG", "EXCLUDED"]:
    subset = out[out.status == status]
    if len(subset):
        print(f"\n=== {status} ({len(subset)}) ===")
        print(subset[["source_file", "raw_value", "error"]].to_string(index=False))
