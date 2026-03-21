# tests/test_query_research.py
import pytest
from pathlib import Path
from scripts.query_research import query_research
from scripts.chroma_manager import ChromaManager


@pytest.fixture
def populated_chroma(tmp_path):
    """Create a Chroma DB with sample research chunks"""
    cm = ChromaManager(chroma_path=str(tmp_path / ".chroma"))
    collection_name = "research_healthcare"

    chunks = [
        {
            "id": "rpt_001_0",
            "text": "信达生物FY2025收入86亿元，同比增长39%，管线进展顺利",
            "metadata": {
                "report_id": "rpt_001",
                "report_type": "sellside",
                "sector": "healthcare",
                "ticker": "1801HK",
                "language": "zh",
                "date": "2026-03-26",
                "section": "业绩概要",
            },
        },
        {
            "id": "rpt_002_0",
            "text": "Eli Lilly GLP-1 franchise revenue exceeded expectations in Q4",
            "metadata": {
                "report_id": "rpt_002",
                "report_type": "sellside",
                "sector": "healthcare",
                "ticker": "LLY",
                "language": "en",
                "date": "2026-01-16",
                "section": "Revenue Analysis",
            },
        },
        {
            "id": "rpt_003_0",
            "text": "ASCO 2025肿瘤领域核心临床突破包括ADC药物和双抗",
            "metadata": {
                "report_id": "rpt_003",
                "report_type": "industry",
                "sector": "healthcare",
                "ticker": "",
                "language": "zh",
                "date": "2025-06-05",
                "section": "会议综述",
            },
        },
    ]

    cm.add_chunks(collection_name, chunks)
    return tmp_path


def test_query_all_healthcare(populated_chroma):
    """Query all healthcare research"""
    results = query_research(
        query="收入增长",
        sector="healthcare",
        chroma_path=str(populated_chroma / ".chroma"),
    )
    assert len(results) > 0
    assert all(r["metadata"]["sector"] == "healthcare" for r in results)


def test_query_by_ticker(populated_chroma):
    """Query filtered by ticker"""
    results = query_research(
        query="revenue growth",
        sector="healthcare",
        tickers=["1801HK"],
        chroma_path=str(populated_chroma / ".chroma"),
    )
    assert len(results) >= 1
    assert all(r["metadata"]["ticker"] == "1801HK" for r in results)


def test_query_by_report_type(populated_chroma):
    """Query filtered by report type"""
    results = query_research(
        query="肿瘤 ADC",
        sector="healthcare",
        report_types=["industry"],
        chroma_path=str(populated_chroma / ".chroma"),
    )
    assert len(results) >= 1
    assert all(r["metadata"]["report_type"] == "industry" for r in results)
