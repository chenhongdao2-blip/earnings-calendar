# tests/test_classify_report.py
import pytest
from scripts.classify_report import classify_report, parse_filename


class TestParseFilename:
    """Test filename-based classification."""

    def test_cmsi_sellside_with_ticker(self):
        meta = parse_filename("20260116-Eli Lilly (LLY US) - Updates on JPM conference and business progress.pdf")
        assert meta["date"] == "2026-01-16"
        assert "LLY" in meta["tickers"]
        assert meta["language"] == "en"

    def test_cmsi_chinese_report(self):
        meta = parse_filename("20260116-礼来制药+(LLY+US)+-+JPM26大会更新及业务进展梳理.pdf")
        assert meta["date"] == "2026-01-16"
        assert "LLY" in meta["tickers"]
        assert meta["language"] == "zh"

    def test_hk_ticker_pattern(self):
        meta = parse_filename("20260204-QingSong Health (2661 HK) - AI-powered full-cycle health loop.pdf")
        assert "2661HK" in meta["tickers"]
        assert meta["date"] == "2026-02-04"

    def test_industry_report_no_ticker(self):
        meta = parse_filename("20250605-全球医药、医疗行业 - 2025 ASCO年会：肿瘤领域核心临床突破与亮点.pdf")
        assert meta["date"] == "2025-06-05"
        assert meta["tickers"] == []
        assert meta["report_type"] == "industry"

    def test_sector_report_chinese(self):
        meta = parse_filename("20250210-全球医药、医疗行业 - 人工智能在医疗领域应用.pdf")
        assert meta["report_type"] == "industry"
        assert meta["language"] == "zh"

    def test_company_initiation(self):
        meta = parse_filename("20260123-Intuitive Surgical (ISRG O) - From da Vinci to Ion.pdf")
        assert "ISRG" in meta["tickers"]
        assert meta["report_type"] == "sellside"

    def test_detect_language_suffix_c(self):
        meta = parse_filename("20240410-Global Pharmaceutical & Healthcare - AI application_C.pdf")
        assert meta["language"] == "zh"

    def test_detect_language_suffix_e(self):
        meta = parse_filename("20240410-Global Pharmaceutical & Healthcare - AI application.pdf")
        assert meta["language"] == "en"


class TestClassifyReport:
    """Test full classification (filename + sector matching)."""

    def test_match_sector_from_ticker_map(self, tmp_path):
        """Ticker found in data/ maps to correct sector"""
        # Create a mock data dir
        (tmp_path / "data" / "healthcare" / "1801HK_信达生物").mkdir(parents=True)
        meta = classify_report(
            "20260326-信达生物 (1801 HK) - FY2025业绩.pdf",
            data_dir=tmp_path / "data"
        )
        assert meta["sector"] == "healthcare"
        assert "1801HK" in meta["tickers"]
