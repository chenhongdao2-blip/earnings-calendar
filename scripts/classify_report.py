"""
Auto-classify research reports from filename patterns.

Handles CMSI-style naming: {YYYYMMDD}-{Title} ({Ticker} {Market}) - {Subtitle}.pdf
Also detects language (zh/en), report_type (sellside/industry/filing).
"""

import re
from pathlib import Path
from typing import Dict, Any, List, Optional


# Known ticker patterns: (TICKER MARKET) or (TICKER+MARKET) — require parens or + delimiter
_TICKER_PATTERN = re.compile(
    r'[\(（]\s*([A-Z0-9]{1,6})\s*[\+\s]+(HK|US|O|OQ|SS|SZ|N)\s*[\)）]'
)

# HK numeric tickers: (2661 HK)
_HK_TICKER_PATTERN = re.compile(
    r'[\(（]\s*(\d{1,5})\s*[\+\s]*HK\s*[\)）]'
)

# Date prefix: YYYYMMDD
_DATE_PATTERN = re.compile(r'^(\d{4})(\d{2})(\d{2})')

# Industry/sector keywords that indicate non-company reports
_INDUSTRY_KEYWORDS = [
    "全球医药", "医疗行业", "Global Pharmaceutical", "Healthcare",
    "行业", "Industry", "Sector", "市场更新", "年会", "大会",
    "Metabolic series", "Immunology and Inflammation",
]


def parse_filename(filename: str) -> Dict[str, Any]:
    """
    Parse a research report filename into metadata.

    Args:
        filename: PDF filename (not full path)

    Returns:
        Dict with: date, tickers, language, report_type, title
    """
    stem = Path(filename).stem

    # Extract date
    date_match = _DATE_PATTERN.match(stem)
    date = f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}" if date_match else ""

    # Extract tickers
    tickers = []
    for match in _HK_TICKER_PATTERN.finditer(stem):
        tickers.append(f"{match.group(1)}HK")
    for match in _TICKER_PATTERN.finditer(stem):
        ticker = match.group(1)
        market = match.group(2)
        normalized = f"{ticker}HK" if market == "HK" else ticker
        if normalized not in tickers:
            tickers.append(normalized)

    # Detect language
    if stem.endswith("_C") or stem.endswith("+C"):
        language = "zh"
    elif stem.endswith("_E") or stem.endswith("+E"):
        language = "en"
    elif any('\u4e00' <= c <= '\u9fff' for c in stem):
        language = "zh"
    else:
        language = "en"

    # Detect report type
    is_industry = any(kw in stem for kw in _INDUSTRY_KEYWORDS)
    if is_industry and not tickers:
        report_type = "industry"
    else:
        report_type = "sellside"

    # Extract title (part after the dash following date)
    title = stem
    if date_match:
        title = stem[len(date_match.group(0)):].lstrip("-").strip()

    return {
        "date": date,
        "tickers": tickers,
        "language": language,
        "report_type": report_type,
        "title": title,
    }


def classify_report(
    filename: str,
    data_dir: Path = None,
) -> Dict[str, Any]:
    """
    Full classification: filename parsing + sector matching from data/.

    Args:
        filename: PDF filename
        data_dir: Path to data/ directory for ticker→sector lookup

    Returns:
        Dict with: date, tickers, language, report_type, sector, title
    """
    meta = parse_filename(filename)

    # Try to match sector from data/ directory structure
    meta["sector"] = ""
    if data_dir and meta["tickers"]:
        ticker_to_sector = _build_ticker_sector_map(data_dir)
        for ticker in meta["tickers"]:
            if ticker in ticker_to_sector:
                meta["sector"] = ticker_to_sector[ticker]
                break

    # Default sector for industry reports
    if not meta["sector"] and meta["report_type"] == "industry":
        if any(kw in filename for kw in ["医药", "Pharmaceutical", "Healthcare", "Pharma"]):
            meta["sector"] = "healthcare"
        elif any(kw in filename for kw in ["科技", "TMT", "Tech"]):
            meta["sector"] = "tmt"

    return meta


def _build_ticker_sector_map(data_dir: Path) -> Dict[str, str]:
    """Build ticker → sector mapping from data/ folder structure."""
    ticker_map = {}
    if not data_dir.exists():
        return ticker_map

    for sector_dir in data_dir.iterdir():
        if not sector_dir.is_dir() or sector_dir.name.startswith("."):
            continue
        sector = sector_dir.name
        for company_dir in sector_dir.iterdir():
            if not company_dir.is_dir():
                continue
            # Folder name format: {ticker}_{chinese_name}
            folder_name = company_dir.name
            ticker = folder_name.split("_")[0] if "_" in folder_name else folder_name
            ticker_map[ticker] = sector
    return ticker_map
