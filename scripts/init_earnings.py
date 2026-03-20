#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Initialize earnings folder structure for a company.

Usage:
    python scripts/init_earnings.py --ticker 1801.HK --sector healthcare \\
        --date 2026-03-26 --period FY2025 --company-cn 信达生物
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

VALID_SECTORS = ["healthcare", "automotive", "tmt", "consumer", "financials", "industrials", "energy", "real_estate"]

def validate_date(date_str: str) -> bool:
    """Validate date format YYYY-MM-DD"""
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def init_earnings_folder(
    base_path: str,
    ticker: str,
    sector: str,
    date: str,
    period: str,
    company_cn: Optional[str] = None,
    time: str = "TBC",
    language: str = "中文"
) -> Path:
    """
    Initialize earnings folder structure.

    Args:
        base_path: Base directory (usually project root)
        ticker: Stock ticker (e.g., "1801.HK")
        sector: Sector name (must be in VALID_SECTORS)
        date: Event date (YYYY-MM-DD)
        period: Reporting period (e.g., "FY2025", "1H2026")
        company_cn: Chinese company name (optional, for folder naming)
        time: Event time (default: "TBC")
        language: Event language (default: "��文")

    Returns:
        Path to created earnings folder

    Raises:
        ValueError: If inputs are invalid
    """
    # Validate inputs
    if not validate_date(date):
        raise ValueError(f"Invalid date format: {date}. Expected YYYY-MM-DD")

    if sector not in VALID_SECTORS:
        raise ValueError(f"Unknown sector: {sector}. Must be one of {VALID_SECTORS}")

    # Build paths
    base_path = Path(base_path)

    # Ticker folder name: remove dots and add company name if provided
    ticker_clean = ticker.replace(".", "")
    ticker_folder = f"{ticker_clean}_{company_cn}" if company_cn else ticker_clean

    earnings_folder = base_path / "data" / sector / ticker_folder / "earnings" / f"{date}_{period}"

    # Create directory structure
    earnings_folder.mkdir(parents=True, exist_ok=True)
    (earnings_folder / "reports" / "flash").mkdir(parents=True, exist_ok=True)
    (earnings_folder / "reports" / "formal").mkdir(parents=True, exist_ok=True)
    (earnings_folder / "media").mkdir(parents=True, exist_ok=True)

    # Load templates
    template_dir = base_path / "templates" / "earnings"

    # Create transcript.md from template
    transcript_template = (template_dir / "transcript_template.md").read_text()
    transcript = transcript_template.format(
        company_cn=company_cn or "公司名",
        ticker=ticker,
        period=period,
        date=date,
        time=time,
        language=language
    )
    (earnings_folder / "transcript.md").write_text(transcript)

    # Create metadata.json from template
    metadata_template = json.loads((template_dir / "metadata_template.json").read_text())
    metadata_template["event"]["date"] = date
    metadata_template["event"]["time"] = time
    metadata_template["event"]["period"] = period
    metadata_template["event"]["language"] = language

    (earnings_folder / "metadata.json").write_text(
        json.dumps(metadata_template, indent=2, ensure_ascii=False)
    )

    print(f"✓ Created earnings folder: {earnings_folder}")
    print(f"  - transcript.md")
    print(f"  - metadata.json")
    print(f"  - reports/flash/")
    print(f"  - reports/formal/")
    print(f"  - media/")

    return earnings_folder

def main():
    parser = argparse.ArgumentParser(description="Initialize earnings folder structure")
    parser.add_argument("--ticker", required=True, help="Stock ticker (e.g., 1801.HK)")
    parser.add_argument("--sector", required=True, choices=VALID_SECTORS, help="Sector")
    parser.add_argument("--date", required=True, help="Event date (YYYY-MM-DD)")
    parser.add_argument("--period", required=True, help="Reporting period (e.g., FY2025)")
    parser.add_argument("--company-cn", help="Chinese company name")
    parser.add_argument("--time", default="TBC", help="Event time (default: TBC)")
    parser.add_argument("--language", default="中文", help="Event language")

    args = parser.parse_args()

    init_earnings_folder(
        base_path=".",
        ticker=args.ticker,
        sector=args.sector,
        date=args.date,
        period=args.period,
        company_cn=args.company_cn,
        time=args.time,
        language=args.language
    )

if __name__ == "__main__":
    main()
