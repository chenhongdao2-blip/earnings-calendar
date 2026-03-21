"""
Batch ingest all research materials from multiple source folders.

Usage:
    python -m scripts.ingest_all [--dry-run] [--skip-vectorize]
"""

from pathlib import Path
from typing import Dict, Any, List

from scripts.ingest_reports import ingest_folder

# Source folder → override mapping
# Each entry: (path, overrides_dict)
SOURCES: List[Dict[str, Any]] = [
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/01_行业报告_AI医疗",
        "overrides": {"report_type": "industry", "sub_type": "ai_healthcare"},
        "label": "01_行业报告_AI医疗",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/02_公司业绩会_纪要",
        "overrides": {"report_type": "earnings_call"},
        "label": "02_公司业绩会_纪要",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/03_JPM医疗大会",
        "overrides": {"report_type": "conference", "sub_type": "jpm"},
        "label": "03_JPM医疗大会",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/04_招股书_IPO",
        "overrides": {"report_type": "filing", "sub_type": "ipo"},
        "label": "04_招股书_IPO",
    },
    # 05_��频文件 — skipped (no PDFs)
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/06_药企研报_覆盖",
        "overrides": {"report_type": "sellside"},
        "label": "06_药企研报_覆盖",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/07_创新药_研发",
        "overrides": {"report_type": "industry", "sub_type": "drug_rd"},
        "label": "07_创新药_研发",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/08_医疗科技_数字疗法",
        "overrides": {"report_type": "industry", "sub_type": "medtech"},
        "label": "08_医疗科技_数字疗法",
    },
    {
        "path": "~/Desktop/📊 研究报告/NotebookLM_医药资料/10_其他医药资料",
        "overrides": {},  # auto-classify
        "label": "10_其他医药资料",
    },
    {
        "path": "~/Downloads",
        "overrides": {},  # auto-classify
        "label": "~/Downloads 散落PDF",
    },
    {
        "path": "~/Desktop/📊 研究报告/VEEV_卖方研报汇总",
        "overrides": {"report_type": "sellside"},
        "label": "VEEV_卖方研报汇总",
    },
]


def ingest_all(
    project_dir: Path = None,
    dry_run: bool = False,
    skip_vectorize: bool = False,
):
    """Ingest all research materials from all configured sources."""
    if project_dir is None:
        project_dir = Path(__file__).parent.parent

    grand_total = 0
    grand_success = 0
    grand_skipped = 0
    grand_failed = 0

    for source in SOURCES:
        source_path = Path(source["path"]).expanduser()
        label = source["label"]
        overrides = source["overrides"]

        if not source_path.exists():
            print(f"\n--- {label}: NOT FOUND ({source_path}) ---")
            continue

        pdf_count = len(list(source_path.glob("*.pdf")))
        if pdf_count == 0:
            print(f"\n--- {label}: 0 PDFs, skipping ---")
            continue

        print(f"\n{'='*60}")
        print(f"  {label} ({pdf_count} PDFs)")
        print(f"  overrides: {overrides}")
        print(f"{'='*60}")

        result = ingest_folder(
            source_dir=source_path,
            project_dir=project_dir,
            skip_vectorize=skip_vectorize,
            dry_run=dry_run,
            overrides=overrides or None,
            use_symlink=True,
        )

        grand_total += result["total"]
        grand_success += result.get("success", 0)
        grand_skipped += result.get("skipped", 0)
        grand_failed += result.get("failed", 0)

    print(f"\n{'='*60}")
    print(f"  GRAND TOTAL: {grand_total} PDFs")
    print(f"  New: {grand_success}, Skipped: {grand_skipped}, Failed: {grand_failed}")
    print(f"{'='*60}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Batch ingest all research materials")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen")
    parser.add_argument("--skip-vectorize", action="store_true", help="Skip Chroma indexing")
    args = parser.parse_args()

    ingest_all(
        dry_run=args.dry_run,
        skip_vectorize=args.skip_vectorize,
    )


if __name__ == "__main__":
    main()
