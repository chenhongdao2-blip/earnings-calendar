import os
import json
import shutil
import pytest
from pathlib import Path
from scripts.init_earnings import init_earnings_folder

def test_init_earnings_creates_structure(tmp_path):
    """Test that init_earnings creates the correct directory structure"""
    # Copy templates to tmp_path
    project_root = Path(__file__).parent.parent
    src_templates = project_root / "templates" / "earnings"
    dst_templates = tmp_path / "templates" / "earnings"
    dst_templates.mkdir(parents=True, exist_ok=True)

    for template_file in src_templates.glob("*"):
        if template_file.is_file():
            shutil.copy(template_file, dst_templates / template_file.name)

    ticker = "1801.HK"
    sector = "healthcare"
    date = "2026-03-26"
    period = "FY2025"

    result_path = init_earnings_folder(
        base_path=tmp_path,
        ticker=ticker,
        sector=sector,
        date=date,
        period=period
    )

    # Check main folder exists
    expected_path = tmp_path / "data" / sector / ticker.replace('.', '') / "earnings" / f"{date}_{period}"
    assert result_path.exists()
    assert result_path == expected_path

    # Check required files exist
    assert (result_path / "transcript.md").exists()
    assert (result_path / "metadata.json").exists()

    # Check subdirectories exist
    assert (result_path / "reports" / "flash").exists()
    assert (result_path / "reports" / "formal").exists()
    assert (result_path / "media").exists()

    # Check metadata.json is valid JSON
    metadata = json.loads((result_path / "metadata.json").read_text())
    assert metadata["event"]["date"] == date
    assert metadata["event"]["period"] == period

def test_init_earnings_validates_inputs():
    """Test input validation"""
    with pytest.raises(ValueError, match="Invalid date format"):
        init_earnings_folder(".", "1801.HK", "healthcare", "2026-13-40", "FY2025")

    with pytest.raises(ValueError, match="Unknown sector"):
        init_earnings_folder(".", "1801.HK", "invalid_sector", "2026-03-26", "FY2025")
