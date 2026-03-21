"""
Research report ingestion pipeline.

Usage:
    # Single report
    python -m scripts.ingest_reports --file report.pdf

    # Folder of reports
    python -m scripts.ingest_reports --folder ~/Downloads/HC/

    # Dry run
    python -m scripts.ingest_reports --folder ~/Downloads/HC/ --dry-run
"""

import os
import shutil
from pathlib import Path
from typing import Dict, Any, Optional

from scripts.classify_report import classify_report
from scripts.pdf_chunker import extract_pdf_text, chunk_by_section
from scripts.research_index import ResearchIndex


def ingest_single(
    file_path: Path | str,
    project_dir: Path | str = ".",
    skip_vectorize: bool = False,
    overrides: Dict[str, Any] = None,
    use_symlink: bool = False,
) -> Dict[str, Any]:
    """
    Ingest a single research report.

    Steps: classify -> copy to canonical path -> chunk -> vectorize -> register

    Args:
        file_path: Path to the PDF/DOCX
        project_dir: Root of earnings-output
        skip_vectorize: Skip Chroma indexing (for testing)
        overrides: Manual overrides for classification

    Returns:
        Dict with success, report_id, report_type, sector, dest_path
    """
    file_path = Path(file_path)
    project_dir = Path(project_dir)

    if not file_path.exists():
        return {"success": False, "error": f"File not found: {file_path}"}

    # 0. Dedup check — skip if filename already in index
    index = ResearchIndex(index_path=project_dir / "research_index.json")
    existing = [r for r in index._reports if Path(r["file_path"]).name == file_path.name]
    if existing:
        return {"success": True, "skipped": True, "report_id": existing[0]["id"],
                "report_type": existing[0]["report_type"], "sector": existing[0]["sector"],
                "dest_path": existing[0]["file_path"], "chunk_count": existing[0].get("chunk_count", 0)}

    # 1. Classify
    meta = classify_report(
        file_path.name,
        data_dir=project_dir / "data",
    )
    if overrides:
        meta.update(overrides)

    # Default sector fallback
    if not meta.get("sector"):
        meta["sector"] = "healthcare"  # Most common, user can override

    report_type = meta.get("report_type", "sellside")
    sector = meta["sector"]

    # 2. Link or copy to canonical path
    dest_dir = project_dir / "research" / report_type / sector
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / file_path.name

    if not dest_path.exists():
        if use_symlink:
            os.symlink(file_path.resolve(), dest_path)
        else:
            shutil.copy2(file_path, dest_path)

    # 3. Register in index (already loaded for dedup check)
    report_id = index.add_report({
        "file_path": str(dest_path.relative_to(project_dir)),
        "report_type": report_type,
        "sector": sector,
        "tickers": meta.get("tickers", []),
        "date": meta.get("date", ""),
        "language": meta.get("language", "zh"),
        "title_cn": meta.get("title", "") if meta.get("language") == "zh" else "",
        "title_en": meta.get("title", "") if meta.get("language") == "en" else "",
    })

    # 4. Chunk and vectorize
    chunk_count = 0
    if not skip_vectorize and file_path.suffix.lower() == ".pdf":
        text = extract_pdf_text(file_path)
        if text and len(text) > 100:
            chunks = chunk_by_section(text)
            collection_name = f"research_{sector}"

            from scripts.chroma_manager import ChromaManager
            cm = ChromaManager(chroma_path=str(project_dir / ".chroma"))

            chroma_chunks = []
            for i, chunk in enumerate(chunks):
                chroma_chunks.append({
                    "id": f"{report_id}_{i}",
                    "text": chunk["text"],
                    "metadata": {
                        "report_id": report_id,
                        "report_type": report_type,
                        "sector": sector,
                        "ticker": meta["tickers"][0] if meta["tickers"] else "",
                        "language": meta.get("language", "zh"),
                        "date": meta.get("date", ""),
                        "section": chunk["section_title"],
                    },
                })

            cm.add_chunks(collection_name, chroma_chunks)
            chunk_count = len(chroma_chunks)

            index.mark_indexed(report_id, chunk_count=chunk_count)

    # 5. Save index
    index.save()

    return {
        "success": True,
        "report_id": report_id,
        "report_type": report_type,
        "sector": sector,
        "dest_path": str(dest_path),
        "chunk_count": chunk_count,
    }


def ingest_folder(
    source_dir: Path | str,
    project_dir: Path | str = ".",
    skip_vectorize: bool = False,
    dry_run: bool = False,
    overrides: Dict[str, Any] = None,
    use_symlink: bool = False,
) -> Dict[str, Any]:
    """
    Ingest all PDFs in a folder.

    Args:
        source_dir: Folder containing PDFs
        project_dir: Root of earnings-output
        skip_vectorize: Skip Chroma indexing
        dry_run: Print what would happen without doing it
        overrides: Classification overrides applied to all files
        use_symlink: Use symlinks instead of copying files

    Returns:
        Dict with total, success, failed, skipped, results
    """
    source_dir = Path(source_dir)
    project_dir = Path(project_dir)

    pdf_files = list(source_dir.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {source_dir}")

    if dry_run:
        for pdf in pdf_files:
            meta = classify_report(pdf.name, data_dir=project_dir / "data")
            print(f"  {pdf.name}")
            print(f"    -> type={meta['report_type']} sector={meta.get('sector', '?')} "
                  f"tickers={meta['tickers']} lang={meta['language']}")
        return {"total": len(pdf_files), "success": 0, "failed": 0, "dry_run": True}

    results = []
    success = 0
    skipped = 0
    failed = 0

    for pdf in pdf_files:
        try:
            result = ingest_single(
                file_path=pdf,
                project_dir=project_dir,
                skip_vectorize=skip_vectorize,
                overrides=overrides,
                use_symlink=use_symlink,
            )
            results.append(result)
            if result.get("skipped"):
                skipped += 1
            elif result["success"]:
                success += 1
                print(f"  OK {pdf.name} -> {result['report_type']}/{result['sector']}")
            else:
                failed += 1
                print(f"  FAIL {pdf.name}: {result.get('error', 'unknown')}")
        except Exception as e:
            failed += 1
            print(f"  FAIL {pdf.name}: {e}")

    print(f"\nDone: {success} new, {skipped} skipped, {failed} failed out of {len(pdf_files)}")
    return {"total": len(pdf_files), "success": success, "skipped": skipped, "failed": failed, "results": results}


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Ingest research reports")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=str, help="Single PDF to ingest")
    group.add_argument("--folder", type=str, help="Folder of PDFs to ingest")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen")
    parser.add_argument("--skip-vectorize", action="store_true", help="Skip Chroma indexing")
    parser.add_argument("--sector", type=str, help="Override sector")

    args = parser.parse_args()
    project_dir = Path(__file__).parent.parent

    overrides = {}
    if args.sector:
        overrides["sector"] = args.sector

    if args.file:
        result = ingest_single(
            file_path=args.file,
            project_dir=project_dir,
            skip_vectorize=args.skip_vectorize,
            overrides=overrides or None,
        )
        print(f"\nResult: {result}")
    else:
        ingest_folder(
            source_dir=args.folder,
            project_dir=project_dir,
            skip_vectorize=args.skip_vectorize,
            dry_run=args.dry_run,
        )


if __name__ == "__main__":
    main()
