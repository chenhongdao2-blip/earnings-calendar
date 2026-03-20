import json
import pytest
from pathlib import Path
from scripts.vectorize_earnings import vectorize_earnings_call
from scripts.chroma_manager import ChromaManager

@pytest.fixture
def sample_earnings_folder(tmp_path):
    """Create sample earnings folder with paragraphs.jsonl"""
    sector = "healthcare"
    ticker = "1801HK_信达生物"
    date_period = "2026-03-26_FY2025"

    earnings_path = tmp_path / "data" / sector / ticker / "earnings" / date_period
    earnings_path.mkdir(parents=True)

    # Create sample paragraphs.jsonl
    paragraphs = [
        {
            "id": "1801HK_FY2025_revenue",
            "type": "financial_metric",
            "metric": "revenue",
            "text": "公司2025全年收入达到RMB 8.5亿元，同比增长32%",
            "metadata": {
                "ticker": "1801.HK",
                "date": "2026-03-26",
                "period": "FY2025",
                "type": "financial_metric",
                "sector": "healthcare"
            }
        },
        {
            "id": "1801HK_FY2025_asset_tyvyt",
            "type": "pipeline_update",
            "asset": "达伯舒",
            "text": "达伯舒在鼻咽癌一线治疗的III期临床试验进展顺利",
            "metadata": {
                "ticker": "1801.HK",
                "date": "2026-03-26",
                "type": "pipeline_update",
                "sector": "healthcare",
                "asset": "达伯舒",
                "stage": "Phase III"
            }
        }
    ]

    jsonl_path = earnings_path / "paragraphs.jsonl"
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for para in paragraphs:
            f.write(json.dumps(para, ensure_ascii=False) + "\n")

    return earnings_path

def test_vectorize_earnings_call(sample_earnings_folder, tmp_path):
    """Test vectorizing an earnings call"""
    chroma_manager = ChromaManager(chroma_path=str(tmp_path / ".chroma"))

    result = vectorize_earnings_call(
        earnings_folder=str(sample_earnings_folder),
        chroma_manager=chroma_manager
    )

    assert result["success"] is True
    assert result["chunk_count"] == 2
    assert result["collection"] == "healthcare_earnings"

    # Verify chunks were added
    results = chroma_manager.query(
        collection_name="healthcare_earnings",
        query_text="收入",
        n_results=5
    )

    assert len(results["ids"]) >= 1

def test_chroma_index_creation(sample_earnings_folder, tmp_path):
    """Test .chroma_index.json creation"""
    chroma_manager = ChromaManager(chroma_path=str(tmp_path / ".chroma"))

    vectorize_earnings_call(
        earnings_folder=str(sample_earnings_folder),
        chroma_manager=chroma_manager
    )

    # Check index file was created
    ticker_folder = sample_earnings_folder.parent.parent
    index_path = ticker_folder / "earnings" / ".chroma_index.json"

    assert index_path.exists()

    index_data = json.loads(index_path.read_text())
    assert "2026-03-26_FY2025" in index_data
    assert index_data["2026-03-26_FY2025"]["chunk_count"] == 2
    assert index_data["2026-03-26_FY2025"]["status"] == "completed"
