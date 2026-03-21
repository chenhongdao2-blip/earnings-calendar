import pytest
from pathlib import Path
from scripts.chroma_manager import ChromaManager

@pytest.fixture
def chroma_manager(tmp_path):
    """Create ChromaManager with temp directory"""
    return ChromaManager(chroma_path=str(tmp_path / ".chroma"))

def test_chroma_init_creates_directory(chroma_manager, tmp_path):
    """Test that Chroma initializes and creates directory"""
    assert (tmp_path / ".chroma").exists()

def test_create_collection(chroma_manager):
    """Test creating a sector collection"""
    collection = chroma_manager.get_or_create_collection("healthcare_earnings")
    assert collection is not None
    assert collection.name == "healthcare_earnings"

def test_add_chunks_to_collection(chroma_manager):
    """Test adding chunks with metadata"""
    collection = chroma_manager.get_or_create_collection("healthcare_earnings")

    chunks = [
        {
            "id": "1801HK_FY2025_revenue",
            "text": "公司2025全年收入达到RMB 8.5亿元，同比增长32%",
            "metadata": {
                "ticker": "1801.HK",
                "date": "2026-03-26",
                "type": "financial_metric",
                "metric": "revenue"
            }
        }
    ]

    chroma_manager.add_chunks(collection.name, chunks)

    # Query to verify
    results = collection.query(
        query_texts=["收入 revenue"],
        n_results=1
    )

    assert len(results["ids"][0]) == 1
    assert results["ids"][0][0] == "1801HK_FY2025_revenue"

def test_query_with_filters(chroma_manager):
    """Test querying with metadata filters"""
    collection = chroma_manager.get_or_create_collection("healthcare_earnings")

    # Add multiple chunks
    chunks = [
        {
            "id": "1801HK_revenue",
            "text": "信达生物收入增长",
            "metadata": {"ticker": "1801.HK", "type": "financial_metric"}
        },
        {
            "id": "2269HK_revenue",
            "text": "药明生物收入增长",
            "metadata": {"ticker": "2269.HK", "type": "financial_metric"}
        }
    ]

    chroma_manager.add_chunks(collection.name, chunks)

    # Query with filter
    results = chroma_manager.query(
        collection_name="healthcare_earnings",
        query_text="收入",
        filters={"ticker": "1801.HK"},
        n_results=5
    )

    assert len(results["ids"]) >= 1
    assert all("1801HK" in id for id in results["ids"])
