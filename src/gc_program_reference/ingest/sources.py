"""
Registry of upstream data sources.

Each entry declares a source name, the fiscal years / files it covers, and
enough metadata that ingest/pull.py never needs source-specific logic.
Add new fiscal years here as PSPC/TBS publish them -- nothing else in the
ingest stage should need to change.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SourceFile:
    filename: str
    url: str
    fiscal_year: str | None = None  # e.g. "2025-2026"; None if not year-specific


@dataclass(frozen=True)
class Source:
    name: str
    subdir: str
    license_note: str
    files: list[SourceFile] = field(default_factory=list)


SOURCES: dict[str, Source] = {
    "infobase": Source(
        name="GC InfoBase (DP/DRR program-level data)",
        subdir="infobase",
        license_note="Open Government Licence - Canada",
        files=[
            SourceFile(
                "rbpo_rppo_en.csv",
                "https://open.canada.ca/data/dataset/a35cf382-690c-4221-a971-cf0fd189a46f/"
                "resource/64774bc1-c90a-4ae2-a3ac-d9b50673a895/download/rbpo_rppo_en.csv",
            ),
            SourceFile(
                "pipo_irpo_en.csv",
                "https://open.canada.ca/data/dataset/"
                "b15ee8d7-2ac0-4656-8330-6c60d085cda8/resource/"
                "069fba50-2a06-414e-9db8-800d3e8a0953/download/pipo_irpo_en.csv",
            ),
            SourceFile(
                "dd-dd-iii.xlsx",
                "https://open.canada.ca/data/dataset/"
                "b15ee8d7-2ac0-4656-8330-6c60d085cda8/resource/"
                "7a7458f2-b427-465b-8bef-523bc773d2b2/download/dd-dd-iii.xlsx",
            ),
        ],
    ),
    "coa_programs": Source(
        name="Government-wide Chart of Accounts - PROG codes",
        subdir="coa",
        license_note="Open Government Licence - Canada",
        files=[
            # From 2026-27, PSPC publishes one bilingual file with no -eng/-fra
            # suffix (added to open.canada.ca 2026-11-16). Earlier years are
            # English-only files ending in -eng. normalize.py accepts both.
            SourceFile(
                "cp-pc-2627.csv",
                "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2627.csv",
                fiscal_year="2026-2027",
            ),
            SourceFile(
                "cp-pc-2526-eng.csv",
                "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2526-eng.csv",
                fiscal_year="2025-2026",
            ),
            SourceFile(
                "cp-pc-2425-eng.csv",
                "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2425-eng.csv",
                fiscal_year="2024-2025",
            ),
            SourceFile(
                "cp-pc-2324-eng.csv",
                "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2324-eng.csv",
                fiscal_year="2023-2024",
            ),
            SourceFile(
                "cp-pc-2223-eng.csv",
                "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2223-eng.csv",
                fiscal_year="2022-2023",
            ),
            # NOTE: FY2018-19 through FY2021-22 exist upstream too, but predate
            # or straddle the PAA -> DRF transition (see docs/background.md).
            # Add them here once the concordance stage has explicit handling
            # for the transition boundary -- don't silently include them.
        ],
    ),
    "gcorgname": Source(
        name="GCOrgName canonical org reference",
        subdir="gcorgname",
        license_note="See CPDI-CPDI/GCOrgName repository license",
        files=[
            SourceFile(
                "gc_org_info.csv",
                "https://raw.githubusercontent.com/CPDI-CPDI/GCOrgName/main/gc_org_info.csv",
            ),
            SourceFile(
                "gc_concordance.csv",
                "https://raw.githubusercontent.com/CPDI-CPDI/GCOrgName/main/gc_concordance.csv",
            ),
        ],
    ),
    "service_inventory": Source(
        name="GC Service Inventory",
        subdir="service_inventory",
        license_note="Open Government Licence - Canada",
        files=[
            SourceFile(
                "service.csv",
                "https://open.canada.ca/data/dataset/"
                "3ac0d080-6149-499a-8b06-7ce5f00ec56c/resource/"
                "c0cf9766-b85b-48c3-b295-34f72305aaf6/download/service.csv",
            ),
            SourceFile(
                "service-std.csv",
                "https://open.canada.ca/data/dataset/"
                "3ac0d080-6149-499a-8b06-7ce5f00ec56c/resource/"
                "8736cd7e-9bf9-4a45-9eee-a6cb3c43c07e/download/service-std.csv",
            ),
            SourceFile(
                "service_inventory_2018-2023.csv",
                "https://open.canada.ca/data/dataset/"
                "3ac0d080-6149-499a-8b06-7ce5f00ec56c/resource/"
                "3acf79c0-a5f5-4d9a-a30d-fb5ceba4b60a/download/"
                "service_inventory_2018-2023.csv",
            ),
            SourceFile(
                "service_standards_2018-2023.csv",
                "https://open.canada.ca/data/dataset/"
                "3ac0d080-6149-499a-8b06-7ce5f00ec56c/resource/"
                "272143a7-533e-42a1-b72d-622116474a21/download/"
                "service_standards_2018-2023.csv",
            ),
        ],
    ),
    "ifoi": Source(
        name="Inventory of Federal Organizations and Interests",
        subdir="ifoi",
        license_note="Open Government Licence - Canada",
        files=[
            SourceFile(
                "ifoi_roif_en.csv",
                "https://open.canada.ca/data/dataset/a35cf382-690c-4221-a971-cf0fd189a46f/resource/7c131a87-7784-4208-8e5c-043451240d95/download/ifoi_roif_en.csv",
            ),
        ],
    ),
}
