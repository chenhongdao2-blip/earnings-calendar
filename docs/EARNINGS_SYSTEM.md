# Earnings Data Organization System - Usage Guide

## Overview

This system stores and indexes earnings call data with asset-indication-level granularity for medical/biotech investment research.

**Key Features:**
- Human-readable Markdown transcripts
- Structured JSON extraction with medical specificity
- Vector search via Chroma + Zhipu embeddings
- Sector-sharded collections for scalability

## Quick Start

### 1. Initialize Earnings Folder

```bash
python scripts/init_earnings.py \
    --ticker 1801.HK \
    --sector healthcare \
    --date 2026-03-26 \
    --period FY2025 \
    --company-cn 信达生物
```

Creates:
```
data/healthcare/1801HK_信达生物/earnings/2026-03-26_FY2025/
├── transcript.md          # Edit this manually
├── metadata.json
├── reports/flash/
├── reports/formal/
└── media/
```

### 2. Fill in Transcript

Edit `transcript.md` with earnings call content. See `examples/sample_earnings/` for format.

### 3. Generate Structured Data

**(Phase 2, not yet implemented)**

```bash
python scripts/extract_structured.py \
    --transcript data/healthcare/1801HK_信达生物/earnings/2026-03-26_FY2025/transcript.md
```

Generates:
- `structured.json` - Investment-grade structured data
- `paragraphs.jsonl` - Asset-indication level chunks

### 4. Vectorize

```bash
python scripts/vectorize_earnings.py \
    --earnings-folder data/healthcare/1801HK_信达生物/earnings/2026-03-26_FY2025
```

Indexes chunks into Chroma collection `healthcare_earnings`.

### 5. Query

```python
from scripts.chroma_manager import ChromaManager

cm = ChromaManager()

# Semantic search
results = cm.query(
    collection_name="healthcare_earnings",
    query_text="PD-1 临床进展",
    n_results=10
)

# Filtered search
results = cm.query(
    collection_name="healthcare_earnings",
    query_text="收入增长驱动因素",
    filters={"ticker": "1801.HK"},
    n_results=5
)
```

## File Formats

### transcript.md

Human-readable Markdown with sections:
- Management Presentation
- Q&A Session
- Key Takeaways

See `templates/earnings/transcript_template.md`.

### structured.json

Investment-grade structured extraction:

```json
{
  "metadata": {...},
  "financials": {
    "revenue": {
      "value": 850000000,
      "yoy_growth": 0.32,
      "vs_consensus": 0.03
    }
  },
  "pipeline": [
    {
      "asset": "达伯舒",
      "target": "PD-1",
      "indications": [...]
    }
  ],
  "catalysts": [...],
  "qa_themes": [...]
}
```

### paragraphs.jsonl

One JSON object per line, asset-indication level:

```jsonl
{"id": "...", "type": "pipeline_update", "asset": "...", "text": "...", "metadata": {...}}
```

## Query Patterns

### Cross-Company Asset Comparison

```python
# Find all PD-1 assets with 2026 catalysts
results = cm.query(
    collection_name="healthcare_earnings",
    query_text="PD-1 临床进展 催化剂",
    filters={
        "$and": [
            {"type": "pipeline_update"},
            {"target": "PD-1"}
        ]
    }
)
```

### Historical Tracking

```python
# Track management tone on pricing over time
results = cm.query(
    collection_name="healthcare_earnings",
    query_text="医保谈判 定价策略",
    filters={
        "ticker": "1801.HK",
        "type": "qa_issue"
    }
)
```

## Configuration

### Environment Variables

Copy `.env.example` to `.env`:

```bash
ZHIPUAI_API_KEY=your_api_key_here
CHROMA_PATH=.chroma
```

### Supported Sectors

- healthcare
- automotive
- tmt
- consumer
- financials
- industrials
- energy
- real_estate

## Architecture

See `docs/plans/2026-03-20-earnings-data-organization-design.md` for full design.

**Directory Structure:**
```
data/{sector}/{ticker}/earnings/{date}_{period}/
├── transcript.md
├── structured.json
├── paragraphs.jsonl
├── metadata.json
├── reports/
│   ├── flash/
│   └── formal/
└── media/

.chroma/
├── healthcare_earnings/
├── automotive_earnings/
└── tmt_earnings/
```

## Troubleshooting

### Zhipu API Key Not Set

If you see "Warning: ZHIPUAI_API_KEY not set", set it in `.env`:

```bash
echo "ZHIPUAI_API_KEY=your_key" >> .env
```

### Collection Not Found

If querying fails with "Collection not found", ensure you've vectorized data first:

```bash
python scripts/vectorize_earnings.py --earnings-folder path/to/earnings/folder
```

### Encoding Errors

All files use UTF-8 encoding. If you see encoding errors, ensure your text editor saves as UTF-8.

## Next Steps (Phase 2)

- Automated extraction: `scripts/extract_structured.py`
- Skill integration: Update `/earnings` to save to new structure
- Query UI: Web interface for vector search
- Backup tools: `scripts/backup_chroma.py`
