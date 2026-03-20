#!/usr/bin/env python3
"""
Vectorize earnings call data into Chroma.

Usage:
    python scripts/vectorize_earnings.py --earnings-folder data/healthcare/1801HK_信达生物/earnings/2026-03-26_FY2025
"""

import argparse
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from scripts.chroma_manager import ChromaManager

def extract_sector_from_path(earnings_folder: str) -> str:
    """Extract sector from earnings folder path"""
    path = Path(earnings_folder)
    # Path format: data/{sector}/{ticker}/earnings/{date_period}
    parts = path.parts
    if "data" in parts:
        sector_idx = parts.index("data") + 1
        return parts[sector_idx]
    raise ValueError(f"Cannot extract sector from path: {earnings_folder}")

def vectorize_earnings_call(
    earnings_folder: str,
    chroma_manager: ChromaManager = None
) -> Dict[str, Any]:
    """
    Vectorize earnings call from paragraphs.jsonl.

    Args:
        earnings_folder: Path to earnings folder (e.g., data/healthcare/.../2026-03-26_FY2025)
        chroma_manager: ChromaManager instance (creates new if None)

    Returns:
        Dict with success, chunk_count, collection name
    """
    earnings_path = Path(earnings_folder)

    if not earnings_path.exists():
        raise FileNotFoundError(f"Earnings folder not found: {earnings_folder}")

    paragraphs_file = earnings_path / "paragraphs.jsonl"

    if not paragraphs_file.exists():
        raise FileNotFoundError(f"paragraphs.jsonl not found in {earnings_folder}")

    # Extract sector for collection name
    sector = extract_sector_from_path(earnings_folder)
    collection_name = f"{sector}_earnings"

    # Initialize Chroma if not provided
    if chroma_manager is None:
        chroma_manager = ChromaManager()

    # Load chunks from JSONL
    chunks = []
    with open(paragraphs_file, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if line.strip():
                try:
                    chunk_data = json.loads(line)
                except json.JSONDecodeError as e:
                    raise ValueError(
                        f"Invalid JSON at line {line_num} in {paragraphs_file}: {e}"
                    ) from e
                for key in ("id", "text", "metadata"):
                    if key not in chunk_data:
                        raise KeyError(
                            f"Missing required key '{key}' at line {line_num} in {paragraphs_file}"
                        )
                chunks.append({
                    "id": chunk_data["id"],
                    "text": chunk_data["text"],
                    "metadata": chunk_data["metadata"]
                })

    if not chunks:
        print(f"Warning: No chunks found in {paragraphs_file}")
        return {"success": False, "chunk_count": 0, "collection": collection_name}

    # Add to Chroma
    chroma_manager.add_chunks(collection_name, chunks)

    # Update .chroma_index.json
    date_period = earnings_path.name
    update_chroma_index(earnings_path.parent, date_period, len(chunks), collection_name)

    return {
        "success": True,
        "chunk_count": len(chunks),
        "collection": collection_name
    }

def update_chroma_index(
    earnings_base_folder: Path,
    date_period: str,
    chunk_count: int,
    collection_name: str
):
    """
    Update .chroma_index.json with vectorization status.

    Args:
        earnings_base_folder: Path to earnings/ folder (parent of date_period)
        date_period: Date_period string (e.g., "2026-03-26_FY2025")
        chunk_count: Number of chunks vectorized
        collection_name: Chroma collection name
    """
    index_path = earnings_base_folder / ".chroma_index.json"

    # Load existing index or create new
    if index_path.exists():
        try:
            index_data = json.loads(index_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"Warning: Corrupted {index_path}, recreating as empty index")
            index_data = {}
    else:
        index_data = {}

    # Update entry
    index_data[date_period] = {
        "indexed_at": datetime.now().isoformat(),
        "chunk_count": chunk_count,
        "collection": collection_name,
        "status": "completed"
    }

    # Save
    index_path.write_text(json.dumps(index_data, indent=2, ensure_ascii=False))
    print(f"✓ Updated .chroma_index.json: {date_period}")

def main():
    parser = argparse.ArgumentParser(description="Vectorize earnings call data")
    parser.add_argument(
        "--earnings-folder",
        required=True,
        help="Path to earnings folder containing paragraphs.jsonl"
    )

    args = parser.parse_args()

    result = vectorize_earnings_call(args.earnings_folder)

    if result["success"]:
        print(f"\n✓ Vectorization complete:")
        print(f"  - Chunks: {result['chunk_count']}")
        print(f"  - Collection: {result['collection']}")
    else:
        print("\n✗ Vectorization failed")
        exit(1)

if __name__ == "__main__":
    main()
