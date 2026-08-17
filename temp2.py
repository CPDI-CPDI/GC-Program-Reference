"""
Compare organization identifiers between:
  - rbpo_rppo_en.csv   (DP/DRR Expenditures & FTE by Program and Organization)
    uses: organization_id, organization
  - ifoi_roif_en.csv   (Inventory of Federal Organizations and Interests)
    uses: org_id, dept_id, legal_title, applied_title

These are two different TBS ID schemes that happen to overlap in range,
which is what caused the gc_concordance.csv bug (ifoi's org_id=256 landing
in the infobaseID column instead of a real organization_id). This script
checks how far that mismatch goes across the full dataset, not just OIC/OPC.
"""

import pandas as pd
from pathlib import Path

RESOURCES = Path("resources")

rbpo = pd.read_csv(RESOURCES / "infobase" / "rbpo_rppo_en.csv")
ifoi = pd.read_csv(RESOURCES / "ifoi" / "ifoi_roif_en.csv")

rbpo_ids = rbpo[["organization_id", "organization"]].drop_duplicates()
rbpo_ids.columns = ["id", "name"]
rbpo_ids["source"] = "rbpo (organization_id)"

ifoi_ids = ifoi[["org_id", "legal_title", "applied_title"]].drop_duplicates()
ifoi_ids["name"] = ifoi_ids["applied_title"].fillna(ifoi_ids["legal_title"])
ifoi_ids = ifoi_ids[["org_id", "name"]]
ifoi_ids.columns = ["id", "name"]
ifoi_ids["source"] = "ifoi (org_id)"

rbpo_id_set = set(rbpo_ids["id"])
ifoi_id_set = set(ifoi_ids["id"])

print(f"Unique organization_id values in rbpo: {len(rbpo_id_set)}")
print(f"Unique org_id values in ifoi:          {len(ifoi_id_set)}")
print(f"IDs present in both:                   {len(rbpo_id_set & ifoi_id_set)}")
print(f"IDs only in rbpo:                      {len(rbpo_id_set - ifoi_id_set)}")
print(f"IDs only in ifoi:                      {len(ifoi_id_set - rbpo_id_set)}")

# For IDs present in both, check whether the name roughly matches --
# a same-ID-different-org situation would be a red flag like the OIC/OPC case.
merged = rbpo_ids.merge(ifoi_ids, on="id", suffixes=("_rbpo", "_ifoi"))
merged["name_match"] = merged.apply(
    lambda r: str(r["name_rbpo"]).strip().lower() in str(r["name_ifoi"]).strip().lower()
    or str(r["name_ifoi"]).strip().lower() in str(r["name_rbpo"]).strip().lower(),
    axis=1,
)
mismatches = merged[~merged["name_match"]]
print(f"\nSame ID, name doesn't obviously match ({len(mismatches)} rows):")
print(mismatches[["id", "name_rbpo", "name_ifoi"]].to_string(index=False))

# Specifically check: does any single ifoi org_id correspond to MULTIPLE
# distinct rbpo organization_ids once we match on name similarity? This is
# the OIC/OPC pattern (one merged ifoi entity, two live InfoBase orgs).
print("\n--- Known merged-entity check: OIC / OPC ---")
for keyword in ["Information Commissioner", "Privacy Commissioner"]:
    match = rbpo_ids[rbpo_ids["name"].str.contains(keyword, case=False, na=False)]
    print(f"\nrbpo rows matching '{keyword}':")
    print(match.to_string(index=False))

ifoi_match = ifoi_ids[ifoi_ids["name"].str.contains("Information and Privacy", case=False, na=False)]
print("\nifoi row for the merged office:")
print(ifoi_match.to_string(index=False))

merged.to_csv("infobase_org_id_comparison.csv", index=False)
print("\nFull comparison written to infobase_org_id_comparison.csv")
