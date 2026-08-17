"""
Data-quality checks run in CI against everything in data/.

These are intentionally strict: a failure here means the derived tables no
longer match the schema/methodology docs, which should block a merge rather
than silently ship a broken reference table.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
SCHEMA_DIR = BASE_DIR / "src" / "gc_program_reference" / "schema"


def _load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text())


def check_schema(table_name: str) -> list[str]:
    """Validate every row of data/{table_name}.csv against its JSON schema."""
    errors = []
    csv_path = DATA_DIR / f"{table_name}.csv"
    if not csv_path.exists():
        return [f"{csv_path} does not exist"]
    schema = _load_schema(table_name)
    df = pd.read_csv(csv_path)
    records = json.loads(df.to_json(orient="records", date_format="iso"))
    validator = jsonschema.Draft7Validator(schema)
    for i, record in enumerate(records):
        for err in validator.iter_errors(record):
            errors.append(f"{table_name}.csv row {i}: {err.message}")
    return errors


def check_composite_key_uniqueness(table_name: str, key_cols: list[str]) -> list[str]:
    csv_path = DATA_DIR / f"{table_name}.csv"
    if not csv_path.exists():
        return [f"{csv_path} does not exist"]
    df = pd.read_csv(csv_path)
    dupes = df[df.duplicated(subset=key_cols, keep=False)]
    if dupes.empty:
        return []
    return [
        (
            f"{table_name}.csv has duplicate composite key {key_cols}: "
            f"{dupes[key_cols].drop_duplicates().to_dict('records')}"
        )
    ]


def check_concordance_referential_integrity() -> list[str]:
    """Every (fy, dept, code) referenced in program_concordance.csv must exist
    in program_reference.csv."""
    errors = []
    ref_path = DATA_DIR / "program_reference.csv"
    conc_path = DATA_DIR / "program_concordance.csv"
    if not ref_path.exists() or not conc_path.exists():
        return ["program_reference.csv or program_concordance.csv missing"]

    ref = pd.read_csv(ref_path)
    ref_keys = set(zip(ref.fiscal_year, ref.department_id, ref.program_code))

    conc = pd.read_csv(conc_path)
    for _, row in conc.iterrows():
        from_key = (row.from_fy, row.from_department_id, row.from_code)
        to_key = (row.to_fy, row.to_department_id, row.to_code)
        if from_key not in ref_keys:
            errors.append(f"concordance references unknown 'from' program: {from_key}")
        if to_key not in ref_keys:
            errors.append(f"concordance references unknown 'to' program: {to_key}")
    return errors


def run_all() -> int:
    all_errors = []
    all_errors += check_schema("program_reference")
    all_errors += check_schema("program_concordance")
    all_errors += check_composite_key_uniqueness(
        "program_reference", ["fiscal_year", "department_id", "program_code"]
    )
    all_errors += check_concordance_referential_integrity()

    if all_errors:
        print(f"FAILED: {len(all_errors)} validation error(s)\n")
        for e in all_errors:
            print(f"  - {e}")
        return 1

    print("All validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(run_all())
