"""
Data-quality checks run in CI against everything in data/.

These are intentionally strict: a failure here means the derived tables no
longer match the schema/methodology docs, which should block a merge rather
than silently ship a broken reference table.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import jsonschema
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
SCHEMA_DIR = BASE_DIR / "src" / "gc_program_reference" / "schema"


def _load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text())


def check_schema(table_name: str) -> list[str]:
    """Validate every row of data/{table_name}.csv against its JSON schema.

    Reads string-typed columns with dtype=str explicitly -- otherwise
    pandas infers numeric-looking columns (like department_id) as int64,
    and json-serializing an int64 produces a JSON number, which fails a
    schema that (correctly) requires a string. This is a validator
    artifact, not a real data problem, so it's fixed here rather than by
    loosening the schema.
    """
    errors = []
    csv_path = DATA_DIR / f"{table_name}.csv"
    if not csv_path.exists():
        return [f"{csv_path} does not exist"]
    schema = _load_schema(table_name)
    string_cols = [
        name
        for name, prop in schema.get("properties", {}).items()
        if prop.get("type") == "string"
        or (isinstance(prop.get("type"), list) and "string" in prop["type"])
    ]
    df = pd.read_csv(csv_path, dtype={col: str for col in string_cols})
    records = json.loads(df.to_json(orient="records", date_format="iso"))
    validator = jsonschema.Draft7Validator(schema)

    # Deduplicate by (json-path, message-with-value-stripped) so a
    # systemic issue affecting hundreds of rows reports once with a count
    # and one example row, not one line per row.
    seen: dict[tuple, dict] = {}
    for i, record in enumerate(records):
        for err in validator.iter_errors(record):
            path = tuple(err.path)
            key = (path, err.validator, repr(err.validator_value))
            if key not in seen:
                seen[key] = {"path": path, "message": err.message, "row": i, "count": 0}
            seen[key]["count"] += 1

    for entry in seen.values():
        field = ".".join(str(p) for p in entry["path"]) or "(row)"
        errors.append(
            f"{table_name}.csv field '{field}': {entry['message']} "
            f"(first seen row {entry['row']}, {entry['count']} row(s) total)"
        )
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


def run_all(report_path: Path | None = None) -> int:
    """Run every check and print + optionally write a report file.

    Checks on program_concordance.csv are reported as SKIP, not FAIL, while
    that file doesn't exist -- the cross-year concordance stage isn't built
    yet, and a permanently red report trains people to ignore it.
    """
    concordance_built = (DATA_DIR / "program_concordance.csv").exists()
    checks = [
        ("schema: program_reference", lambda: check_schema("program_reference")),
        (
            "composite key uniqueness: program_reference",
            lambda: check_composite_key_uniqueness(
                "program_reference", ["fiscal_year", "department_id", "program_code"]
            ),
        ),
        (
            "composite key uniqueness: program_code_by_year",
            lambda: check_composite_key_uniqueness(
                "program_code_by_year", ["program_code", "department_id"]
            ),
        ),
        (
            "schema: program_concordance",
            (lambda: check_schema("program_concordance")) if concordance_built else None,
        ),
        (
            "referential integrity: program_concordance -> program_reference",
            check_concordance_referential_integrity if concordance_built else None,
        ),
    ]

    lines = []
    all_errors = []
    lines.append(f"Validation report -- {datetime.now(timezone.utc).isoformat()}")
    lines.append("=" * 60)

    for name, fn in checks:
        if fn is None:
            lines.append(f"\n[SKIP] {name} (program_concordance.csv not built yet)")
            continue
        errors = fn()
        all_errors += errors
        status = "PASS" if not errors else f"FAIL ({len(errors)} error(s))"
        lines.append(f"\n[{status}] {name}")
        for e in errors:
            lines.append(f"  - {e}")

    lines.append("\n" + "=" * 60)
    if all_errors:
        lines.append(f"RESULT: FAILED -- {len(all_errors)} total error(s)")
    else:
        lines.append("RESULT: All validation checks passed.")

    report = "\n".join(lines)
    print(report)

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report + "\n")
        print(f"\nReport written to {report_path}")

    return 1 if all_errors else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=DATA_DIR / "validation_report.txt",
        help="Path to write the report to (default: data/validation_report.txt). "
        "Pass --out=- to skip writing a file.",
    )
    args = parser.parse_args()
    out_path = None if str(args.out) == "-" else args.out
    sys.exit(run_all(out_path))
