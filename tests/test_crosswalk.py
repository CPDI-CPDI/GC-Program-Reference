import pandas as pd

from gc_program_reference.transform import normalize
from gc_program_reference.transform.crosswalk import build_crosswalk


def _ref_rows():
    rows = []
    for fy in ["2023-2024", "2024-2025", "2025-2026"]:
        rows.append((fy, "1", "ISS00", True, None, "Internal services"))
        rows.append((fy, "1", "ISS01", False, "ISS00", "Management and Oversight Services"))
    # dropped after 2023-24
    rows.append(("2023-2024", "1", "ABC01", False, "ABC00", "Old Program"))
    # renamed in 2025-26, same code
    rows.append(("2024-2025", "1", "ABC02", False, "ABC00", "Grants"))
    rows.append(("2025-2026", "1", "ABC02", False, "ABC00", "Grants and Contributions"))
    return pd.DataFrame(
        rows,
        columns=[
            "fiscal_year", "department_id", "program_code",
            "is_core_responsibility", "core_responsibility_code", "program_title_en",
        ],
    )


def test_one_row_per_code_one_column_per_year():
    out = build_crosswalk(_ref_rows())
    assert len(out) == 4
    assert list(out.columns[5:8]) == ["2023-2024", "2024-2025", "2025-2026"]
    iss = out[out.program_code == "ISS00"].iloc[0]
    assert iss["2025-2026"] == "Internal services"


def test_blank_cell_when_code_not_published():
    out = build_crosswalk(_ref_rows()).set_index("program_code")
    assert out.loc["ABC01", "2023-2024"] == "Old Program"
    assert pd.isna(out.loc["ABC01", "2025-2026"])
    assert out.loc["ABC01", "last_fy"] == "2023-2024"


def test_title_change_is_flagged():
    out = build_crosswalk(_ref_rows()).set_index("program_code")
    assert out.loc["ABC02", "title_changed"]
    assert not out.loc["ISS01", "title_changed"]


def test_core_responsibility_listed_before_its_programs():
    codes = build_crosswalk(_ref_rows()).program_code.tolist()
    assert codes.index("ISS00") < codes.index("ISS01")


def test_load_prog_codes_emits_every_core_responsibility_once(tmp_path, monkeypatch):
    coa = tmp_path / "coa"
    coa.mkdir()
    pd.DataFrame(
        {
            "Dept-specific_Particulier-au-min_eng": ["007 - Env"] * 3,
            "Prog-core-resp-code_Code-prog-resp-essent": ["BAA00", "BAA00", "ISS10"],
            "Prog-core-resp-name_Nom-prog-resp-essent_eng": [
                "Clean air", "Clean air", "Internal services",
            ],
            "Prog-inv-code_Code-rep-prog": ["BAA01", "BAA02", "ISS11"],
            "Prog-inv-name_Nom-rep-prog_eng": ["Air A", "Air B", "Management"],
        }
    ).to_csv(coa / "cp-pc-2526-eng.csv", index=False)
    monkeypatch.setattr(normalize, "RESOURCES_DIR", tmp_path)
    concordance = pd.DataFrame({"gc_orgID": [2237], "rg": [7], "infobaseID": [137]})

    rows = pd.DataFrame(normalize.load_prog_codes("2025-2026", concordance))
    crs = rows[rows.is_core_responsibility]
    assert sorted(crs.program_code) == ["BAA00", "ISS10"]  # ISS10 counts, once each
    assert crs.set_index("program_code").loc["BAA00", "program_title_en"] == "Clean air"
    progs = rows[~rows.is_core_responsibility]
    assert sorted(progs.program_code) == ["BAA01", "BAA02", "ISS11"]
    assert set(progs.core_responsibility_code) == {"BAA00", "ISS10"}


def _write_coa(path, extra_cols=None):
    data = {
        "Dept-specific_Particulier-au-min_eng": ["001 - Agriculture"],
        "Prog-core-resp-code_Code-prog-resp-essent": ["BWN00"],
        "Prog-core-resp-name_Nom-prog-resp-essent_eng": ["Markets"],
        "Prog-inv-code_Code-rep-prog": ["BWN01"],
        "Prog-inv-name_Nom-rep-prog_eng": ["Trade"],
    }
    data.update(extra_cols or {})
    pd.DataFrame(data).to_csv(path, index=False, encoding="utf-8-sig")


def test_bilingual_2627_file_is_found_and_read(tmp_path, monkeypatch):
    # From 2026-27 PSPC publishes cp-pc-2627.csv (no -eng), with French
    # columns alongside the English ones.
    coa = tmp_path / "coa"
    coa.mkdir()
    _write_coa(coa / "cp-pc-2627.csv", {"Prog-inv-name_Nom-rep-prog_fra": ["Commerce"]})
    monkeypatch.setattr(normalize, "RESOURCES_DIR", tmp_path)
    concordance = pd.DataFrame({"gc_orgID": [2222], "rg": [1], "infobaseID": [1]})

    rows = pd.DataFrame(normalize.load_prog_codes("2026-2027", concordance))
    assert sorted(rows.program_code) == ["BWN00", "BWN01"]
    assert set(rows.fiscal_year) == {"2026-2027"}


def test_renamed_column_fails_with_clear_message(tmp_path, monkeypatch):
    coa = tmp_path / "coa"
    coa.mkdir()
    df_path = coa / "cp-pc-2627.csv"
    _write_coa(df_path)
    pd.read_csv(df_path).rename(
        columns={"Prog-inv-code_Code-rep-prog": "Program code"}
    ).to_csv(df_path, index=False)
    monkeypatch.setattr(normalize, "RESOURCES_DIR", tmp_path)

    import pytest

    with pytest.raises(KeyError, match="Prog-inv-code_Code-rep-prog"):
        normalize.load_prog_codes("2026-2027", pd.DataFrame())
