from pathlib import Path

import pytest

from pumpkin_intelligence.ingest import IngestError, read_usda_csv


def test_read_usda_csv_accepts_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "source.csv"
    path.write_text(
        "\ufeffYear,Geo Level,State,State ANSI,Commodity,Data Item,Value\n"
        "2025,STATE,ILLINOIS,17,PUMPKINS,PUMPKINS - ACRES HARVESTED,\"1,250\"\n",
        encoding="utf-8",
    )
    fieldnames, rows = read_usda_csv(path)
    assert "Year" in fieldnames
    assert rows[0]["Value"] == "1,250"


def test_read_usda_csv_rejects_missing_column(tmp_path: Path) -> None:
    path = tmp_path / "source.csv"
    path.write_text("Year,Value\n2025,100\n", encoding="utf-8")
    with pytest.raises(IngestError, match="missing required columns"):
        read_usda_csv(path)


def test_read_usda_csv_rejects_extra_field(tmp_path: Path) -> None:
    path = tmp_path / "source.csv"
    path.write_text(
        "Year,Geo Level,State,State ANSI,Commodity,Data Item,Value\n"
        "2025,STATE,ILLINOIS,17,PUMPKINS,PUMPKINS - ACRES HARVESTED,100,EXTRA\n",
        encoding="utf-8",
    )
    with pytest.raises(IngestError, match="unexpected extra fields"):
        read_usda_csv(path)
