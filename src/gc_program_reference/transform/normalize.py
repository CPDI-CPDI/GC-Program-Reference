"""
Build data/program_reference.csv from resources/.

Reads the PROG code CSVs (per fiscal year) and InfoBase's rbpo_rppo_en.csv /
pipo_irpo_en.csv, resolves department names to canonical IDs via GCOrgName's
gc_concordance.csv, and writes one row per (fiscal_year, department_id,
program_code) as defined in docs/data-dictionary.md.

STATUS: skeleton only. TODO:
  - implement PROG CSV parsing per docs/background.md's code format
    (ZZZ00 = core responsibility, ZZZ01-99 = program)
  - implement department name -> department_id resolution using
    resources/gcorgname/gc_concordance.csv
  - implement the InfoBase join on (fiscal_year, department_id, program_code)
    to populate expenditures / fte where available
  - write data/program_reference.csv with full provenance columns
"""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
RESOURCES_DIR = BASE_DIR / "resources"
DATA_DIR = BASE_DIR / "data"


def load_prog_codes(fiscal_year: str):
    """Parse resources/coa/cp-pc-{FY}-eng.csv into program rows.

    TODO: implement. Return an iterable of dicts matching the
    program_reference schema (minus expenditures/fte, populated later).
    """
    raise NotImplementedError


def resolve_department_id(department_name_raw: str) -> str:
    """Look up the canonical department_id for a raw department name/label
    as it appears in a given source file, via GCOrgName's concordance table.

    TODO: implement. Should raise (not silently guess) on unresolvable names
    so gaps in GCOrgName's coverage surface as pipeline failures, not silent
    data loss.
    """
    raise NotImplementedError


def build_program_reference() -> None:
    """Entry point: writes data/program_reference.csv."""
    raise NotImplementedError


if __name__ == "__main__":
    build_program_reference()
