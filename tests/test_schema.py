"""Schema tests operate against fixture data, not the live data/ folder, so
they pass on a fresh clone before the pipeline has ever been run."""

import json
from pathlib import Path

import jsonschema
import pytest

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "src" / "gc_program_reference" / "schema"


@pytest.fixture
def program_reference_schema():
    return json.loads((SCHEMA_DIR / "program_reference.schema.json").read_text())


def test_valid_program_reference_row(program_reference_schema):
    row = {
        "fiscal_year": "2025-2026",
        "department_id": "tbs",
        "department_name_en": "Treasury Board Secretariat",
        "program_code": "ABC01",
        "is_core_responsibility": False,
        "core_responsibility_code": "ABC00",
        "program_title_en": "Example Program",
        "expenditures": 1000000.0,
        "fte": 12.5,
        "source_dataset": "coa_programs",
        "source_url": "https://donnees-data.tpsgc-pwgsc.gc.ca/ba1/cp-pc/cp-pc-2526-eng.csv",
        "retrieved_date": "2026-08-01",
    }
    jsonschema.validate(row, program_reference_schema)


def test_invalid_program_code_rejected(program_reference_schema):
    row = {
        "fiscal_year": "2025-2026",
        "department_id": "tbs",
        "program_code": "abc1",  # wrong case + wrong length
        "is_core_responsibility": False,
        "program_title_en": "Example Program",
        "source_dataset": "coa_programs",
        "source_url": "https://example.com",
        "retrieved_date": "2026-08-01",
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(row, program_reference_schema)


def test_fiscal_year_format_rejected(program_reference_schema):
    row = {
        "fiscal_year": "2025",  # should be YYYY-YYYY
        "department_id": "tbs",
        "program_code": "ABC01",
        "is_core_responsibility": False,
        "program_title_en": "Example Program",
        "source_dataset": "coa_programs",
        "source_url": "https://example.com",
        "retrieved_date": "2026-08-01",
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(row, program_reference_schema)
