import pandas as pd
from pathlib import Path

RESOURCES = Path("resources")
DATA = Path("data")

ref = pd.read_csv(DATA / "program_reference.csv")
ib = pd.read_csv(RESOURCES / "infobase" / "rbpo_rppo_en.csv")

print("=== fiscal_year values ===")
print("program_reference.csv fiscal_year values:", sorted(ref["fiscal_year"].unique()))
print("rbpo raw year values (min/max):", ib["year"].min(), "-", ib["year"].max())
print("rbpo raw year unique sample:", sorted(ib["year"].unique())[:10], "...")

ib_fy = ib["year"].apply(lambda y: f"{y}-{y+1}")
print("rbpo converted fiscal_year sample:", sorted(ib_fy.unique())[:10])
print("Overlap with program_reference fiscal years:",
      set(ref["fiscal_year"].unique()) & set(ib_fy.unique()))

print("\n=== department_id types/values ===")
print("program_reference department_id dtype:", ref["department_id"].dtype)
print("program_reference department_id sample:", ref["department_id"].unique()[:5])

print("\n=== program_code / program_id formatting ===")
print("program_reference program_code sample:", ref["program_code"].head(10).tolist())
print("rbpo program_id sample:", ib["program_id"].head(10).tolist())
print("rbpo program_id dtype:", ib["program_id"].dtype)

# Try a known-good case by hand: Agriculture (gc_orgID for org 1), program BWN04
print("\n=== manual spot check: org_id=1, program_id=BWN04 ===")
match = ib[(ib["organization_id"] == 1) & (ib["program_id"] == "BWN04")]
print(match[["year", "organization", "program_id", "actual_spending"]].to_string(index=False))

concordance = pd.read_csv(RESOURCES / "gcorgname" / "gc_concordance.csv")
aafc_gcorgid = concordance.loc[concordance["infobaseID"] == 1, "gc_orgID"]
print("Agriculture gc_orgID via infobaseID=1:", aafc_gcorgid.tolist())

ref_match = ref[(ref["program_code"] == "BWN04")]
print("\nprogram_reference rows for program_code=BWN04:")
print(ref_match[["fiscal_year", "department_id", "program_code", "expenditures"]].to_string(index=False))
