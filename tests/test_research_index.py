# tests/test_research_index.py
import pytest
import json
from pathlib import Path
from scripts.research_index import ResearchIndex


@pytest.fixture
def index(tmp_path):
    return ResearchIndex(index_path=tmp_path / "research_index.json")


def test_init_creates_empty_index(index, tmp_path):
    """New index file is created with correct schema"""
    index.save()
    data = json.loads((tmp_path / "research_index.json").read_text())
    assert data["version"] == "1.0"
    assert data["reports"] == []


def test_add_report(index):
    """Can add a report entry and retrieve it"""
    entry = {
        "file_path": "research/sellside/healthcare/20260116_CMSI_LLY_JPM26.pdf",
        "report_type": "sellside",
        "sub_type": "update",
        "sector": "healthcare",
        "tickers": ["LLY"],
        "broker": "CMSI",
        "title_cn": "JPM26大会更新",
        "title_en": "JPM26 update",
        "language": "zh",
        "date": "2026-01-16",
    }
    report_id = index.add_report(entry)
    assert report_id.startswith("rpt_")
    found = index.get_report(report_id)
    assert found["sector"] == "healthcare"
    assert found["tickers"] == ["LLY"]


def test_find_by_ticker(index):
    """Can find reports by ticker"""
    index.add_report({
        "file_path": "a.pdf", "report_type": "sellside", "sector": "healthcare",
        "tickers": ["1801HK"], "date": "2026-01-01",
    })
    index.add_report({
        "file_path": "b.pdf", "report_type": "sellside", "sector": "healthcare",
        "tickers": ["2269HK"], "date": "2026-01-02",
    })
    results = index.find(tickers=["1801HK"])
    assert len(results) == 1
    assert results[0]["tickers"] == ["1801HK"]


def test_find_by_report_type(index):
    """Can filter by report_type"""
    index.add_report({
        "file_path": "a.pdf", "report_type": "sellside", "sector": "healthcare",
        "tickers": ["1801HK"], "date": "2026-01-01",
    })
    index.add_report({
        "file_path": "b.pdf", "report_type": "filing", "sector": "healthcare",
        "tickers": ["1801HK"], "date": "2026-01-02",
    })
    results = index.find(report_types=["filing"])
    assert len(results) == 1
    assert results[0]["report_type"] == "filing"


def test_mark_indexed(index):
    """Can mark a report as indexed with chunk count"""
    rid = index.add_report({
        "file_path": "a.pdf", "report_type": "sellside", "sector": "healthcare",
        "tickers": ["1801HK"], "date": "2026-01-01",
    })
    index.mark_indexed(rid, chunk_count=24)
    report = index.get_report(rid)
    assert report["indexed"] is True
    assert report["chunk_count"] == 24


def test_save_and_load(index, tmp_path):
    """Index persists to disk and reloads correctly"""
    index.add_report({
        "file_path": "a.pdf", "report_type": "sellside", "sector": "healthcare",
        "tickers": ["LLY"], "date": "2026-01-01",
    })
    index.save()

    loaded = ResearchIndex(index_path=tmp_path / "research_index.json")
    results = loaded.find(tickers=["LLY"])
    assert len(results) == 1
