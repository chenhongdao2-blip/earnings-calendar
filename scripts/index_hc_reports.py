#!/usr/bin/env python3
"""
Index HC reports (healthcare sector analysis) for biotech-researcher agent.

This script:
1. Extracts Chinese text from PDFs in ~/Downloads/HC/
2. Chunks by section (not paragraph) for analytical reports
3. Vectorizes using ChromaManager with Zhipu embeddings
4. Creates index in ~/Downloads/HC/.chroma_index/biotech_agent/
5. Does NOT move files - only creates vector index

Usage:
    python scripts/index_hc_reports.py [--dry-run]
"""

import re
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from scripts.chroma_manager import ChromaManager
from scripts.pdf_chunker import extract_pdf_text, chunk_by_section


def extract_date_from_filename(filename: str) -> str:
    """
    Extract date from filename pattern: YYYYMMDD-*.pdf

    Examples:
        20240327-CR Pharmaceutical.pdf -> 2024-03-27
        20240410-Global Pharmaceutical_C.pdf -> 2024-04-10
    """
    match = re.match(r'(\d{4})(\d{2})(\d{2})', filename)
    if match:
        year, month, day = match.groups()
        return f"{year}-{month}-{day}"
    return ""


def categorize_report(filename: str) -> str:
    """
    Categorize report type from filename.

    Categories:
        - company: Company-specific analysis (ticker in filename)
        - sector: Sector/industry theme
        - ai_drug_discovery: AI in drug discovery theme
        - global_pharma: Global pharmaceutical analysis
    """
    filename_lower = filename.lower()

    # Check for ticker patterns (e.g., "3320 HK", "3692 HK")
    if re.search(r'\d{4}\s*hk', filename_lower):
        return "company"

    # Theme detection
    if 'ai application in drug discovery' in filename_lower:
        return "ai_drug_discovery"
    elif 'global pharmaceutical' in filename_lower or 'global pharma' in filename_lower:
        return "global_pharma"
    elif any(keyword in filename_lower for keyword in ['sector', 'industry', 'biotech funding']):
        return "sector"
    else:
        return "company"  # Default to company analysis


def detect_language(filename: str) -> str:
    """
    Detect report language from filename suffix.

    Convention:
        *_C.pdf = Chinese
        *_E.pdf = English
        No suffix = Chinese (default)
    """
    if filename.endswith('_E.pdf'):
        return "en"
    elif filename.endswith('_C.pdf'):
        return "zh"
    else:
        return "zh"  # Chinese is default/primary


def index_hc_reports(hc_folder: Path, dry_run: bool = False):
    """
    Index all HC reports in the folder.

    Args:
        hc_folder: Path to ~/Downloads/HC/
        dry_run: If True, only print what would be done
    """
    pdf_files = list(hc_folder.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {hc_folder}")

    if dry_run:
        print("\n=== DRY RUN - No files will be modified ===\n")
        for pdf in pdf_files[:5]:  # Show first 5
            print(f"Would index: {pdf.name}")
            print(f"  Date: {extract_date_from_filename(pdf.name)}")
            print(f"  Type: {categorize_report(pdf.name)}")
            print(f"  Language: {detect_language(pdf.name)}")
        print(f"... and {len(pdf_files) - 5} more files")
        return

    # Initialize ChromaManager with HC folder .chroma_index
    chroma_index_path = hc_folder / ".chroma_index"
    chroma_index_path.mkdir(parents=True, exist_ok=True)

    cm = ChromaManager(chroma_path=str(chroma_index_path))
    collection_name = "biotech_agent"

    print(f"\nIndexing to collection: {collection_name}")
    print(f"Chroma path: {chroma_index_path}\n")

    total_chunks = 0
    all_chunks = []

    for pdf in pdf_files:
        print(f"Processing: {pdf.name}")

        # Extract text
        text = extract_pdf_text(pdf)
        if not text or len(text) < 100:
            print(f"  ⚠️  Skipped (no text or too short)")
            continue

        # Chunk by section
        chunks = chunk_by_section(text)
        print(f"  ✓ Extracted {len(chunks)} chunks ({len(text)} chars total)")

        # Prepare chunks with metadata
        report_date = extract_date_from_filename(pdf.name)
        report_type = categorize_report(pdf.name)
        language = detect_language(pdf.name)

        for i, chunk in enumerate(chunks):
            chunk_id = f"hc_{pdf.stem}_{i}"
            all_chunks.append({
                "id": chunk_id,
                "text": chunk["text"],
                "metadata": {
                    "source": "our_analysis",
                    "language": language,
                    "filename": pdf.name,
                    "section": chunk["section_title"],
                    "date": report_date,
                    "report_type": report_type,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                }
            })

        total_chunks += len(chunks)

    # Add all chunks to Chroma in batches
    print(f"\n=== Adding {total_chunks} chunks to Chroma ===")
    cm.add_chunks(collection_name, all_chunks)

    # Verify
    collection = cm.get_or_create_collection(collection_name)
    count = collection.count()
    print(f"\n✓ Index created successfully")
    print(f"  Total chunks in collection: {count}")
    print(f"  Location: {chroma_index_path}")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Index HC reports for biotech-researcher agent")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without indexing")
    parser.add_argument("--hc-folder", type=str, default="~/Downloads/HC", help="Path to HC folder")
    args = parser.parse_args()

    hc_folder = Path(args.hc_folder).expanduser()

    if not hc_folder.exists():
        print(f"Error: HC folder not found: {hc_folder}")
        sys.exit(1)

    index_hc_reports(hc_folder, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
