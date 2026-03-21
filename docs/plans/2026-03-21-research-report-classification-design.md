# Research Report Classification & Agent Empowerment System

**Date**: 2026-03-21
**Status**: Approved

## Problem

Research reports (self-authored, sell-side, filings, industry/thematic) are scattered across multiple locations with no unified classification, storage, or retrieval system. The financial agent team (financial-strategist, biotech-researcher, ai-researcher) cannot efficiently access historical research to inform new analysis.

## Solution Overview

A hybrid file system + vector database architecture:
- **Self-authored reports** → stored at company level (`data/{sector}/{ticker}/our_reports/`)
- **External reports** → stored by type (`research/{sellside|filings|industry}/{sector}/`)
- **Unified Chroma collections** → one per sector (`research_{sector}`), metadata-filtered
- **Three-phase agent empowerment**: RAG retrieval → company timelines → auto context assembly

## Architecture: Method B — Unified Collection + Metadata Filtering

### File System Structure

```
earnings-output/
├── data/{sector}/{ticker}/           # Company-level (existing, extended)
│   ├── metadata.json                 # Existing
│   ├── earnings/                     # Existing - earnings calls
│   │   └── {YYYY-MM-DD}_{period}/
│   │       └── paragraphs.jsonl
│   └── our_reports/                  # NEW - self-authored reports
│       ├── initiation/
│       ├── update/
│       ├── flash/
│       └── earnings_summary/
│
├── research/                         # NEW - external reports
│   ├── sellside/                     # Broker/sell-side research
│   │   └── {sector}/
│   │       └── {YYYYMMDD}_{broker}_{ticker}_{title}.pdf
│   ├── filings/                      # Company filings/announcements
│   │   └── {sector}/
│   │       └── {ticker}_{YYYYMMDD}_{filing_type}.pdf
│   └── industry/                     # Industry/thematic reports
│       └── {sector}/
│           └── {YYYYMMDD}_{broker}_{title}.pdf
│
├── research_index.json               # Metadata registry
└── .chroma/                          # Vector DB (existing, expanded)
```

### Metadata Registry: research_index.json

```json
{
  "version": "1.0",
  "reports": [
    {
      "id": "rpt_20260321_001",
      "file_path": "research/sellside/healthcare/20260116_招证国际_LLY_JPM26大会更新.pdf",
      "report_type": "sellside",
      "sub_type": "update",
      "sector": "healthcare",
      "tickers": ["LLY"],
      "broker": "招证国际",
      "title_cn": "JPM26大会更新及业务进展梳理",
      "title_en": "Updates on JPM conference and business progress",
      "language": "zh",
      "date": "2026-01-16",
      "period": null,
      "tags": ["JPM conference", "pipeline"],
      "indexed": true,
      "indexed_at": "2026-03-21T10:00:00Z",
      "chunk_count": 24
    }
  ]
}
```

### Chroma Collection Design

**Collections**: One per sector — `research_{sector}` (8 total)

**Chunk metadata schema**:
```python
metadata = {
    "report_id": "rpt_20260321_001",
    "report_type": "sellside",       # sellside|filing|industry|our_report|earnings
    "sub_type": "update",            # initiation|update|flash|quarterly|annual|...
    "sector": "healthcare",
    "ticker": "LLY",
    "company_cn": "礼来制药",
    "company_en": "Eli Lilly",
    "broker": "招证国际",
    "language": "zh",
    "date": "2026-01-16",
    "section": "管线进展",
    "page": 5
}
```

## Ingestion Pipeline

### Flow

```
Source file (PDF/DOCX)
  → classify_report()    # Auto-classify via filename + first-page parsing
  → file_report()        # Copy to canonical path under research/ or data/
  → chunk_report()       # PDF → section-based paragraphs → paragraphs.jsonl
  → index_report()       # Chunks → Chroma research_{sector} collection
  → register_report()    # Write entry to research_index.json
```

### Core Script: scripts/ingest_reports.py

```python
def ingest_folder(source_dir: str, dry_run=False):
    """Scan folder, batch-import all reports"""

def ingest_single(file_path: str, overrides: dict = None):
    """Import single report, overrides for manual classification"""

def classify_report(file_path: str) -> ReportMeta:
    """
    Auto-classification logic:
    1. Filename parsing: {YYYYMMDD}-{Broker}-{Ticker}-{Title}.pdf
    2. First-page text extraction: broker logo, ticker, industry keywords
    3. Match against existing tickers in data/
    4. Unclassifiable → mark needs_review, skip
    """
```

### File Naming Convention

| Type | Format | Example |
|------|--------|---------|
| sellside | `{YYYYMMDD}_{broker}_{ticker}_{title}.pdf` | `20260116_招证国际_LLY_JPM26大会更新.pdf` |
| filing | `{ticker}_{YYYYMMDD}_{type}.pdf` | `1801HK_20260326_annual_report.pdf` |
| industry | `{YYYYMMDD}_{broker}_{title}.pdf` | `20250605_CMSI_ASCO年会肿瘤突破.pdf` |
| our_report | `{YYYYMMDD}_{sub_type}_{ticker}.docx` | `20260321_initiation_2162HK.docx` |

### Relationship to Existing Pipelines

- `vectorize_earnings.py` — continues handling earnings calls, unchanged
- `index_hc_reports.py` — generalized into `ingest_reports.py` caller
- `chroma_manager.py` — reused as-is, only new collection naming

## Agent Empowerment

### Unified Query Interface: scripts/query_research.py

```python
def query_research(
    query: str,
    sector: str = None,
    tickers: list = None,
    report_types: list = None,   # ["sellside", "our_report", "earnings", ...]
    date_range: tuple = None,    # (start_date, end_date)
    language: str = None,        # "zh" | "en"
    n_results: int = 10
) -> list[dict]:
    """
    Returns: list of {text, metadata, score, source_file}
    """
```

### Phase 1: Intelligent Retrieval (RAG)

Each agent gets `query_research` as a tool:
- **biotech-researcher**: pipeline data, clinical progress, industry comparisons
- **financial-strategist**: historical financial commentary, valuation opinions, comps
- **ai-researcher**: TMT sell-side views, technology trends

### Phase 2: Knowledge Timeline

```python
def build_company_timeline(ticker: str) -> list[TimelineEvent]:
    """
    Aggregate all reports for a company, chronologically ordered:
    - Sell-side rating changes
    - Earnings key metric changes
    - Pipeline milestones
    - Our opinion evolution
    """
```

### Phase 3: Auto Context Assembly

```python
def assemble_context(
    ticker: str,
    report_type: str,
    template: str = None
) -> ReportContext:
    """
    Auto-assemble materials for report writing:
    - Latest financial data (from data/{sector}/{ticker}/)
    - Key views from recent 3 sell-side reports
    - Historical earnings key changes
    - Industry comps data
    - Our previous opinions (if any)
    """
```

### Agent Configuration

Register tools in each agent's config:
```yaml
tools:
  - query_research: Search research report knowledge base
  - build_company_timeline: Build company knowledge timeline
  - assemble_context: Assemble report writing materials
```

## Implementation Phases

| Phase | Scope | Depends On | Deliverable |
|-------|-------|------------|-------------|
| P1a | File system setup + `ingest_reports.py` classification/filing | None | `research/` directory + `research_index.json` |
| P1b | Chroma vectorization + `query_research.py` | P1a | Agent search across all reports |
| P1c | Ingest existing reports (Downloads/HC 137 + Desktop research) | P1b | Knowledge base populated |
| P2 | `build_company_timeline` + agent tool registration | P1c | Company knowledge timeline capability |
| P3 | `assemble_context` + template integration | P2 | Auto material assembly capability |

## Data Sources

| Source | Location | Count | Status |
|--------|----------|-------|--------|
| HC sell-side reports | `~/Downloads/HC/` | 137 PDFs | Previously indexed to separate collection |
| Desktop research | `~/Desktop/📊 研究报告/` | TBD | Empty, future intake point |
| Desktop high-dividend | `~/Desktop/📈 高股息研究专项/` | TBD | To investigate |
| Self-authored earnings | `reports/earnings/` | 6 docx | Generated by /earnings skill |
| Self-authored flash | `reports/flash/` | 3 docx | Generated by /flash skill |
| Existing templates/samples | `templates/` | ~13 files | Mixed templates + sample reports |

## Company Coverage

8 sectors, ~106 companies total:
- Healthcare: 31 companies
- TMT: 32 companies (incl. US-listed: AMZN, BABA, BILI, etc.)
- Automotive: 18 companies
- Consumer: 20 companies
- Energy: 1, Financials: 1, Industrials: 2, Real Estate: 1
- Pharma watchlist (non-coverage): 18 additional companies

## Success Criteria

- [ ] All existing reports classified and indexed
- [ ] Agent can query across report types with metadata filtering
- [ ] New reports can be ingested via single command
- [ ] Company timeline shows chronological knowledge evolution
- [ ] Report writing context auto-assembled from knowledge base
