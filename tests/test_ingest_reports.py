# tests/test_ingest_reports.py
import pytest
import json
from pathlib import Path
from unittest.mock import patch
from scripts.ingest_reports import ingest_single, ingest_folder


@pytest.fixture
def project_dir(tmp_path):
    """Set up a mock project directory with data/ structure"""
    # Create sector dirs
    (tmp_path / "data" / "healthcare" / "1801HK_信达生物").mkdir(parents=True)
    (tmp_path / "data" / "tmt" / "AMZN").mkdir(parents=True)
    # Create research dirs
    for rtype in ["sellside", "filings", "industry"]:
        for sector in ["healthcare", "tmt"]:
            (tmp_path / "research" / rtype / sector).mkdir(parents=True)
    return tmp_path


@pytest.fixture
def sample_pdf(tmp_path):
    """Create a minimal valid PDF for testing"""
    import fitz
    pdf_path = tmp_path / "20260116-信达生物 (1801 HK) - FY2025业绩点评.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "信达生物 FY2025 业绩点评\n收入增长32%\n管线进展顺利")
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


def test_ingest_single_classifies_and_files(project_dir, sample_pdf):
    """Single report ingestion: classify, copy, register"""
    result = ingest_single(
        file_path=sample_pdf,
        project_dir=project_dir,
        skip_vectorize=True,  # Skip Chroma for unit test
    )
    assert result["success"] is True
    assert result["report_type"] == "sellside"
    assert result["sector"] == "healthcare"
    # File should be copied to research/sellside/healthcare/
    dest = project_dir / "research" / "sellside" / "healthcare"
    assert any(dest.iterdir())
    # Should be registered in index
    index_path = project_dir / "research_index.json"
    assert index_path.exists()


def test_ingest_folder_processes_all_pdfs(project_dir, tmp_path):
    """Folder ingestion processes all PDFs"""
    import fitz
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    # Create 2 sample PDFs
    for name in ["20260101-Report A (1801 HK) - Test.pdf", "20260102-Report B (1801 HK) - Test.pdf"]:
        pdf_path = source_dir / name
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), f"Sample content for {name}")
        doc.save(str(pdf_path))
        doc.close()

    results = ingest_folder(
        source_dir=source_dir,
        project_dir=project_dir,
        skip_vectorize=True,
    )
    assert results["total"] == 2
    assert results["success"] >= 1
