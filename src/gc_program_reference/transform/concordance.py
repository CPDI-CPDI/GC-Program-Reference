"""
Build data/program_concordance.csv from data/program_reference.csv.

Compares consecutive fiscal years within the same department_id and proposes
a relationship_type for each program pair, per the rules in
docs/methodology.md. Applies data/manual_overrides.csv last, so confirmed
human judgment calls always win over the automated candidate.

STATUS: skeleton only. TODO:
  - exact_code_match pass: same department_id + program_code across adjacent
    fiscal_years -> relationship_type="continued", confidence=1.0,
    needs_review=False
  - fuzzy_title_match pass (rapidfuzz) for anything not exact-matched:
    propose "renamed" above a similarity threshold (TBD, start ~85),
    otherwise leave as candidate "discontinued"/"new" pairs for review
  - one-to-many / many-to-one title similarity clusters -> propose
    "split_into" / "merged_from", always needs_review=True regardless of
    confidence (see docs/methodology.md - these are never auto-confirmed)
  - explicitly flag every pair crossing the FY2017-2018 -> FY2018-2019
    boundary with review_reason="paa_drf_transition" and skip auto-matching
    entirely for that boundary
  - apply data/manual_overrides.csv: for any (from_fy, from_department_id,
    from_code, to_fy, to_department_id, to_code) present there, overwrite
    the candidate row's relationship_type, confidence=1.0, needs_review=False,
    derivation_method="manual_override"
  - write data/program_concordance.csv
"""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"

TITLE_SIMILARITY_THRESHOLD = 85  # rapidfuzz score, 0-100; tune once real data is in


def propose_concordance() -> None:
    """Entry point: writes data/program_concordance.csv (pre-override candidates)."""
    raise NotImplementedError


def apply_manual_overrides() -> None:
    """Reads data/manual_overrides.csv, overwrites matching rows in
    data/program_concordance.csv. Run after propose_concordance()."""
    raise NotImplementedError


if __name__ == "__main__":
    propose_concordance()
    apply_manual_overrides()
