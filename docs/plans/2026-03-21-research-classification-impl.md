# Research Report Classification & Agent Empowerment — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a report ingestion pipeline that classifies, archives, vectorizes, and indexes research reports, then exposes a unified query interface for the agent team.

**Architecture:** Hybrid file system (company-level for self-authored, type-level for external) + Chroma vector DB (one `research_{sector}` collection per sector, metadata-filtered). Builds on existing `ChromaManager`, `chunk_by_section`, and `extract_pdf_text`.

**Tech Stack:** Python 3.12+, ChromaDB, Zhipu embeddings, PyMuPDF (fitz), pytest

**Design Doc:** `docs/plans/2026-03-21-research-report-classification-design.md`

---

## Task 1: Create Directory Structure & research_index Module

**Files:**
- Create: `research/__init__.py` (empty, marks as package — actually just directory)
- Create: `scripts/research_index.py`
- Test: `tests/test_research_index.py`

**Step 1: Create the directory structure**

```bash
mkdir -p research/sellside/{healthcare,tmt,automotive,consumer,energy,financials,industrials,real_estate}
mkdir -p research/filings/{healthcare,tmt,automotive,consumer,energy,financials,industrials,real_estate}
mkdir -p research/industry/{healthcare,tmt,automotive,consumer,energy,financials,industrials,real_estate}
```

**Step 2: Write the failing test for research_index**

```python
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
```

**Step 3: Run test to verify it fails**

```bash
cd /Users/gcc/earnings-output
source .venv/bin/activate
pytest tests/test_research_index.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.research_index'`

**Step 4: Write minimal implementation**

```python
# scripts/research_index.py
"""
Research report metadata registry.

Manages research_index.json — the central catalog of all indexed reports.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class ResearchIndex:
    """Manages the research_index.json metadata registry."""

    def __init__(self, index_path: str | Path = "research_index.json"):
        self.index_path = Path(index_path)
        if self.index_path.exists():
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
            self._reports: List[Dict[str, Any]] = data.get("reports", [])
        else:
            self._reports = []

    def add_report(self, entry: Dict[str, Any]) -> str:
        """Add a report entry. Returns generated report_id."""
        report_id = f"rpt_{datetime.now().strftime('%Y%m%d')}_{len(self._reports):04d}"
        report = {
            "id": report_id,
            "file_path": entry.get("file_path", ""),
            "report_type": entry.get("report_type", ""),
            "sub_type": entry.get("sub_type", ""),
            "sector": entry.get("sector", ""),
            "tickers": entry.get("tickers", []),
            "broker": entry.get("broker", ""),
            "title_cn": entry.get("title_cn", ""),
            "title_en": entry.get("title_en", ""),
            "language": entry.get("language", "zh"),
            "date": entry.get("date", ""),
            "period": entry.get("period"),
            "tags": entry.get("tags", []),
            "indexed": False,
            "indexed_at": None,
            "chunk_count": 0,
        }
        self._reports.append(report)
        return report_id

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get a report by ID."""
        for r in self._reports:
            if r["id"] == report_id:
                return r
        return None

    def find(
        self,
        tickers: List[str] = None,
        report_types: List[str] = None,
        sector: str = None,
        date_range: tuple = None,
    ) -> List[Dict[str, Any]]:
        """Find reports matching filters."""
        results = self._reports
        if tickers:
            results = [r for r in results if any(t in r.get("tickers", []) for t in tickers)]
        if report_types:
            results = [r for r in results if r.get("report_type") in report_types]
        if sector:
            results = [r for r in results if r.get("sector") == sector]
        if date_range:
            start, end = date_range
            results = [r for r in results if start <= r.get("date", "") <= end]
        return results

    def mark_indexed(self, report_id: str, chunk_count: int):
        """Mark a report as indexed."""
        report = self.get_report(report_id)
        if report:
            report["indexed"] = True
            report["indexed_at"] = datetime.now().isoformat()
            report["chunk_count"] = chunk_count

    def save(self):
        """Persist index to disk."""
        data = {"version": "1.0", "reports": self._reports}
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
```

**Step 5: Run test to verify it passes**

```bash
pytest tests/test_research_index.py -v
```

Expected: All 6 tests PASS

**Step 6: Commit**

```bash
git add research/ scripts/research_index.py tests/test_research_index.py
git commit -m "feat: add research directory structure and ResearchIndex registry"
```

---

## Task 2: Build Report Classifier

**Files:**
- Create: `scripts/classify_report.py`
- Test: `tests/test_classify_report.py`

**Context:** The classifier parses PDF filenames (and optionally first-page text) to determine `report_type`, `sector`, `tickers`, `broker`, `language`, `date`. It must handle the naming patterns seen in `~/Downloads/HC/` (e.g., `20260116-Eli Lilly (LLY US) - Updates on JPM conference.pdf`).

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_classify_report.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write minimal implementation**

```python
# scripts/classify_report.py
"""
Auto-classify research reports from filename patterns.

Handles CMSI-style naming: {YYYYMMDD}-{Title} ({Ticker} {Market}) - {Subtitle}.pdf
Also detects language (zh/en), report_type (sellside/industry/filing).
"""

import re
from pathlib import Path
from typing import Dict, Any, List, Optional


# Known ticker patterns: (TICKER MARKET) or (TICKER+MARKET)
_TICKER_PATTERN = re.compile(
    r'\(?\s*([A-Z0-9]{1,6})\s*[\+\s]*(HK|US|O|OQ|SS|SZ|N)\s*\)?'
)

# HK numeric tickers: (2661 HK)
_HK_TICKER_PATTERN = re.compile(
    r'\(?\s*(\d{1,5})\s*[\+\s]*HK\s*\)?'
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
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_classify_report.py -v
```

Expected: All tests PASS

**Step 5: Commit**

```bash
git add scripts/classify_report.py tests/test_classify_report.py
git commit -m "feat: add report classifier with filename parsing and sector matching"
```

---

## Task 3: Build Ingestion Pipeline

**Files:**
- Create: `scripts/ingest_reports.py`
- Test: `tests/test_ingest_reports.py`
- Modify: `scripts/index_hc_reports.py` (reuse `extract_pdf_text`, `chunk_by_section`)

**Context:** This is the main pipeline script. It uses `classify_report` → copies file → chunks PDF → indexes to Chroma → registers in `research_index.json`. It reuses `extract_pdf_text` and `chunk_by_section` from `index_hc_reports.py`.

**Step 1: Refactor shared chunking utilities out of index_hc_reports.py**

Move `extract_pdf_text`, `chunk_by_section`, `_split_large_section`, `_chunk_by_size` from `scripts/index_hc_reports.py` into a new `scripts/pdf_chunker.py`. Update `index_hc_reports.py` to import from there.

```python
# scripts/pdf_chunker.py
"""
PDF text extraction and section-based chunking.

Shared by ingest_reports.py and index_hc_reports.py.
"""

import re
from pathlib import Path
from typing import List, Dict

import fitz  # pymupdf


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from PDF using pymupdf."""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"Error extracting {pdf_path.name}: {e}")
        return ""


def chunk_by_section(text: str, max_chunk_size: int = 2000) -> List[Dict[str, str]]:
    """
    Chunk text by section markers (Chinese and English patterns).

    Returns list of dicts with keys: text, section_title
    """
    section_pattern = r'(?:[一二三四五六七八九十]+、|[0-9]+\.|##+ |【.*?】)'
    sections = re.split(f'({section_pattern})', text)

    chunks = []
    current_section = "Introduction"
    current_content = ""

    for segment in sections:
        if re.match(section_pattern, segment.strip()):
            if current_content.strip():
                chunks.extend(_split_large_section(current_content, current_section, max_chunk_size))
            current_section = segment.strip()
            current_content = ""
        else:
            current_content += segment

    if current_content.strip():
        chunks.extend(_split_large_section(current_content, current_section, max_chunk_size))

    if not chunks:
        chunks = _chunk_by_size(text, max_chunk_size)

    return chunks


def _split_large_section(content: str, section_title: str, max_size: int) -> List[Dict[str, str]]:
    """Split large section into smaller chunks."""
    content = content.strip()
    if len(content) <= max_size:
        return [{"text": content, "section_title": section_title}]

    paragraphs = re.split(r'\n\s*\n|\n', content)
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current_chunk) + len(para) + 1 <= max_size:
            current_chunk += para + "\n"
        else:
            if current_chunk:
                chunks.append({"text": current_chunk.strip(), "section_title": section_title})
            current_chunk = para + "\n"

    if current_chunk:
        chunks.append({"text": current_chunk.strip(), "section_title": section_title})

    return chunks


def _chunk_by_size(text: str, max_size: int) -> List[Dict[str, str]]:
    """Fallback: chunk by character size."""
    paragraphs = re.split(r'\n\s*\n|\n', text)
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current_chunk) + len(para) + 1 <= max_size:
            current_chunk += para + "\n"
        else:
            if current_chunk:
                chunks.append({"text": current_chunk.strip(), "section_title": "Content"})
            current_chunk = para + "\n"

    if current_chunk:
        chunks.append({"text": current_chunk.strip(), "section_title": "Content"})

    return chunks
```

Update `scripts/index_hc_reports.py` imports at top:

```python
# Replace the local function definitions with:
from scripts.pdf_chunker import extract_pdf_text, chunk_by_section
```

Remove the duplicated functions (`extract_pdf_text`, `chunk_by_section`, `_split_large_section`, `_chunk_by_size`) from `index_hc_reports.py`.

**Step 2: Write the failing test for ingest_reports**

```python
# tests/test_ingest_reports.py
import pytest
import json
from pathlib import Path
from unittest.mock import patch
from scripts.ingest_reports import ingest_single, ingest_folder


@pytest.fixture
def project_dir(tmp_path):
    """Set up a mock project directory with data/ structure"""
    # Create sector dirs
    (tmp_path / "data" / "healthcare" / "1801HK_信达生物").mkdir(parents=True)
    (tmp_path / "data" / "tmt" / "AMZN").mkdir(parents=True)
    # Create research dirs
    for rtype in ["sellside", "filings", "industry"]:
        for sector in ["healthcare", "tmt"]:
            (tmp_path / "research" / rtype / sector).mkdir(parents=True)
    return tmp_path


@pytest.fixture
def sample_pdf(tmp_path):
    """Create a minimal valid PDF for testing"""
    import fitz
    pdf_path = tmp_path / "20260116-信达生物 (1801 HK) - FY2025业绩点评.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "信达生物 FY2025 业绩点评\n���入增长32%\n管线进展顺利")
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


def test_ingest_single_classifies_and_files(project_dir, sample_pdf):
    """Single report ingestion: classify, copy, register"""
    result = ingest_single(
        file_path=sample_pdf,
        project_dir=project_dir,
        skip_vectorize=True,  # Skip Chroma for unit test
    )
    assert result["success"] is True
    assert result["report_type"] == "sellside"
    assert result["sector"] == "healthcare"
    # File should be copied to research/sellside/healthcare/
    dest = project_dir / "research" / "sellside" / "healthcare"
    assert any(dest.iterdir())
    # Should be registered in index
    index_path = project_dir / "research_index.json"
    assert index_path.exists()


def test_ingest_folder_processes_all_pdfs(project_dir, tmp_path):
    """Folder ingestion processes all PDFs"""
    import fitz
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    # Create 2 sample PDFs
    for name in ["20260101-Report A (1801 HK) - Test.pdf", "20260102-Report B (1801 HK) - Test.pdf"]:
        pdf_path = source_dir / name
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), f"Sample content for {name}")
        doc.save(str(pdf_path))
        doc.close()

    results = ingest_folder(
        source_dir=source_dir,
        project_dir=project_dir,
        skip_vectorize=True,
    )
    assert results["total"] == 2
    assert results["success"] >= 1
```

**Step 3: Run test to verify it fails**

```bash
pytest tests/test_ingest_reports.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 4: Write minimal implementation**

```python
# scripts/ingest_reports.py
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
) -> Dict[str, Any]:
    """
    Ingest a single research report.

    Steps: classify → copy to canonical path → chunk → vectorize → register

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

    # 2. Copy to canonical path
    dest_dir = project_dir / "research" / report_type / sector
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / file_path.name

    if not dest_path.exists():
        shutil.copy2(file_path, dest_path)

    # 3. Register in index
    index = ResearchIndex(index_path=project_dir / "research_index.json")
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
) -> Dict[str, Any]:
    """
    Ingest all PDFs in a folder.

    Args:
        source_dir: Folder containing PDFs
        project_dir: Root of earnings-output
        skip_vectorize: Skip Chroma indexing
        dry_run: Print what would happen without doing it

    Returns:
        Dict with total, success, failed, results
    """
    source_dir = Path(source_dir)
    project_dir = Path(project_dir)

    pdf_files = list(source_dir.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {source_dir}")

    if dry_run:
        for pdf in pdf_files:
            meta = classify_report(pdf.name, data_dir=project_dir / "data")
            print(f"  {pdf.name}")
            print(f"    → type={meta['report_type']} sector={meta.get('sector', '?')} "
                  f"tickers={meta['tickers']} lang={meta['language']}")
        return {"total": len(pdf_files), "success": 0, "failed": 0, "dry_run": True}

    results = []
    success = 0
    failed = 0

    for pdf in pdf_files:
        try:
            result = ingest_single(
                file_path=pdf,
                project_dir=project_dir,
                skip_vectorize=skip_vectorize,
            )
            results.append(result)
            if result["success"]:
                success += 1
                print(f"  ✓ {pdf.name} → {result['report_type']}/{result['sector']}")
            else:
                failed += 1
                print(f"  ✗ {pdf.name}: {result.get('error', 'unknown')}")
        except Exception as e:
            failed += 1
            print(f"  ✗ {pdf.name}: {e}")

    print(f"\nDone: {success} success, {failed} failed out of {len(pdf_files)}")
    return {"total": len(pdf_files), "success": success, "failed": failed, "results": results}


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
```

**Step 5: Run tests**

```bash
pytest tests/test_ingest_reports.py tests/test_classify_report.py tests/test_research_index.py -v
```

Expected: All tests PASS

**Step 6: Commit**

```bash
git add scripts/pdf_chunker.py scripts/ingest_reports.py scripts/index_hc_reports.py tests/test_ingest_reports.py
git commit -m "feat: add ingestion pipeline with classify, file, chunk, and register"
```

---

## Task 4: Build Unified Query Interface

**Files:**
- Create: `scripts/query_research.py`
- Test: `tests/test_query_research.py`

**Context:** This is the primary interface agents will use. It queries Chroma `research_{sector}` collections with metadata filters and returns structured results.

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_query_research.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write minimal implementation**

```python
# scripts/query_research.py
"""
Unified query interface for research reports in Chroma.

This is the primary interface agents use to search the knowledge base.
"""

from typing import List, Dict, Any, Optional
from scripts.chroma_manager import ChromaManager


def query_research(
    query: str,
    sector: str = None,
    tickers: List[str] = None,
    report_types: List[str] = None,
    date_range: tuple = None,
    language: str = None,
    n_results: int = 10,
    chroma_path: str = ".chroma",
) -> List[Dict[str, Any]]:
    """
    Search research reports via semantic similarity with metadata filtering.

    Args:
        query: Search query text
        sector: Filter by sector (also determines collection)
        tickers: Filter by ticker(s)
        report_types: Filter by report type(s) ["sellside", "industry", "filing", "our_report", "earnings"]
        date_range: Filter by date range (start, end) as strings
        language: Filter by language ("zh" or "en")
        n_results: Max results to return
        chroma_path: Path to Chroma database

    Returns:
        List of dicts with: text, metadata, score
    """
    cm = ChromaManager(chroma_path=chroma_path)

    # Determine which collections to search
    if sector:
        collection_names = [f"research_{sector}"]
    else:
        # Search all research collections
        all_collections = cm.list_collections()
        collection_names = [c for c in all_collections if c.startswith("research_")]

    # Build Chroma where clause
    where = _build_where_clause(tickers, report_types, language)

    all_results = []

    for coll_name in collection_names:
        try:
            results = cm.query(
                collection_name=coll_name,
                query_text=query,
                filters=where,
                n_results=n_results,
            )
        except Exception:
            continue

        for i, doc_id in enumerate(results["ids"]):
            all_results.append({
                "id": doc_id,
                "text": results["documents"][i],
                "metadata": results["metadatas"][i],
                "score": 1.0 - results["distances"][i],  # Convert distance to similarity
                "collection": coll_name,
            })

    # Sort by score descending, take top n
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results[:n_results]


def _build_where_clause(
    tickers: List[str] = None,
    report_types: List[str] = None,
    language: str = None,
) -> Optional[Dict[str, Any]]:
    """Build Chroma where clause from filters."""
    conditions = []

    if tickers and len(tickers) == 1:
        conditions.append({"ticker": tickers[0]})
    elif tickers and len(tickers) > 1:
        conditions.append({"ticker": {"$in": tickers}})

    if report_types and len(report_types) == 1:
        conditions.append({"report_type": report_types[0]})
    elif report_types and len(report_types) > 1:
        conditions.append({"report_type": {"$in": report_types}})

    if language:
        conditions.append({"language": language})

    if not conditions:
        return None
    elif len(conditions) == 1:
        return conditions[0]
    else:
        return {"$and": conditions}
```

**Step 4: Run tests**

```bash
pytest tests/test_query_research.py -v
```

Expected: All tests PASS

**Step 5: Commit**

```bash
git add scripts/query_research.py tests/test_query_research.py
git commit -m "feat: add unified query_research interface for agent RAG"
```

---

## Task 5: Ingest Existing Reports

**Files:**
- No new files — uses `scripts/ingest_reports.py`

**Context:** Ingest the 137 HC PDFs from `~/Downloads/HC/` and any PDFs in `~/Desktop/📊 研究报告/`. This is the data population step.

**Step 1: Dry-run to verify classification**

```bash
cd /Users/gcc/earnings-output
source .venv/bin/activate
python -m scripts.ingest_reports --folder ~/Downloads/HC/ --dry-run
```

Review output: check tickers, sectors, report types look correct. Fix any classifier issues.

**Step 2: Ingest HC reports**

```bash
python -m scripts.ingest_reports --folder ~/Downloads/HC/ --sector healthcare
```

This will:
- Copy 137 PDFs to `research/sellside/healthcare/` and `research/industry/healthcare/`
- Chunk and vectorize each into `research_healthcare` collection
- Register all in `research_index.json`

Expected: ~137 reports ingested, ~1000+ chunks in Chroma

**Step 3: Ingest Desktop reports (if any)**

```bash
python -m scripts.ingest_reports --folder ~/Desktop/📊\ 研究报告/ --dry-run
# Then without --dry-run if there are files
```

**Step 4: Verify**

```bash
python -c "
from scripts.chroma_manager import ChromaManager
cm = ChromaManager()
for c in cm.list_collections():
    if c.startswith('research_'):
        coll = cm.get_or_create_collection(c)
        print(f'{c}: {coll.count()} chunks')
"
```

**Step 5: Test a query**

```bash
python -c "
from scripts.query_research import query_research
results = query_research('信达生物 ADC 管线', sector='healthcare', n_results=3)
for r in results:
    print(f'[{r[\"score\"]:.2f}] {r[\"metadata\"].get(\"section\", \"\")} - {r[\"text\"][:80]}...')
"
```

**Step 6: Commit the index**

```bash
git add research_index.json research/
git commit -m "feat: ingest existing HC reports into research knowledge base"
```

---

## Task 6: Run Full Test Suite & Final Verification

**Step 1: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests PASS (including existing `test_chroma_manager.py`)

**Step 2: Verify end-to-end**

```bash
python -c "
from scripts.query_research import query_research
from scripts.research_index import ResearchIndex

# Test RAG query
results = query_research('GLP-1 市场', sector='healthcare', n_results=5)
print(f'Query returned {len(results)} results')

# Test index
idx = ResearchIndex()
print(f'Index has {len(idx._reports)} reports')
sellside = idx.find(report_types=['sellside'])
industry = idx.find(report_types=['industry'])
print(f'  Sellside: {len(sellside)}, Industry: {len(industry)}')
"
```

**Step 3: Commit any remaining changes**

```bash
git add -A
git commit -m "feat: complete P1 research classification and RAG system"
```

---

## Summary: What Gets Built

| Component | File | Purpose |
|-----------|------|---------|
| PDF Chunker | `scripts/pdf_chunker.py` | Shared PDF extraction + section chunking |
| Classifier | `scripts/classify_report.py` | Auto-classify from filename/content |
| Index | `scripts/research_index.py` | `research_index.json` CRUD |
| Pipeline | `scripts/ingest_reports.py` | classify → file → chunk → vectorize → register |
| Query | `scripts/query_research.py` | Unified agent search interface |
| Tests | `tests/test_*.py` | 4 new test files, ~20 test cases |
| Data | `research/` + `.chroma/` | 137+ indexed reports |

**Not built yet (P2/P3):**
- `build_company_timeline()` — company knowledge chronology
- `assemble_context()` — auto report writing context
- Agent tool registration in `~/.claude/agents/*/agent.md`
