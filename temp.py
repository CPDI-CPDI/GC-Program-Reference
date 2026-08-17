import re
from pathlib import Path

import pandas as pd

RESOURCES = Path("resources")

# Load the concordance table
concordance = pd.read_csv(RESOURCES / "gcorgname" / "gc_concordance.csv")

rg_to_orgid = dict(zip(concordance["rg"], concordance["gc_orgID"]))
infobaseid_to_orgid = dict(zip(concordance["infobaseID"], concordance["gc_orgID"]))

rows = []

# --- COA files: extract leading integer from Dept-specific field ---
coa_dir = RESOURCES / "coa"
for csv_path in sorted(coa_dir.glob("cp-pc-*-eng.csv")):
    df = pd.read_csv(csv_path)
    dept_col = "Dept-specific_Particulier-au-min_eng"
    for raw_value in df[dept_col].dropna().unique():
        m = re.match(r"^\s*(\d+)", str(raw_value))
        if not m:
            rows.append({
                "source_file": csv_path.name,
                "source": "coa",
                "raw_value": raw_value,
                "extracted_rg": None,
                "resolved_gc_orgID": None,
                "status": "NO_LEADING_NUMBER",
            })
            continue
        rg = int(m.group(1))
        org_id = rg_to_orgid.get(rg)
        rows.append({
            "source_file": csv_path.name,
            "source": "coa",
            "raw_value": raw_value,
            "extracted_rg": rg,
            "resolved_gc_orgID": org_id,
            "status": "OK" if org_id is not None else "UNRESOLVED_RG",
        })

# --- InfoBase file: match organization_id directly ---
infobase_path = RESOURCES / "infobase" / "rbpo_rppo_en.csv"
df_ib = pd.read_csv(infobase_path)
for org_id_raw, org_name in df_ib[["organization_id", "organization"]].drop_duplicates().itertuples(index=False):
    resolved = infobaseid_to_orgid.get(org_id_raw)
    rows.append({
        "source_file": infobase_path.name,
        "source": "infobase",
        "raw_value": f"{org_id_raw} ({org_name})",
        "extracted_rg": None,
        "resolved_gc_orgID": resolved,
        "status": "OK" if resolved is not None else "UNRESOLVED_INFOBASEID",
    })

out = pd.DataFrame(rows)
out.to_csv("department_resolution_check.csv", index=False)

print(f"Total rows checked: {len(out)}")
print(out["status"].value_counts())
print("\nUnresolved rows:")
print(out[out["status"] != "OK"].to_string(index=False))

# --- Cross-check: for departments appearing in both COA and InfoBase,
# do rg-path and infobaseID-path agree on gc_orgID? ---
coa_resolved = out[(out.source == "coa") & (out.status == "OK")][["extracted_rg", "resolved_gc_orgID"]].drop_duplicates()
coa_orgids = set(coa_resolved["resolved_gc_orgID"])
ib_resolved = out[(out.source == "infobase") & (out.status == "OK")]
ib_orgids = set(ib_resolved["resolved_gc_orgID"])

overlap = coa_orgids & ib_orgids
print(f"\ngc_orgIDs resolved by both COA and InfoBase paths: {len(overlap)}")
print(f"COA-only gc_orgIDs: {len(coa_orgids - ib_orgids)}")
print(f"InfoBase-only gc_orgIDs: {len(ib_orgids - coa_orgids)}")
