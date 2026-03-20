# Earnings Data Organization System Design

**Date**: 2026-03-20
**Status**: Approved
**Author**: Claude + GCC

## Executive Summary

This document describes the architecture for organizing, storing, and retrieving earnings call data for covered companies. The system supports:

- **Human-readable storage**: Markdown transcripts with Git version control
- **Structured extraction**: JSON files with asset-indication-catalyst level granularity
- **AI-powered retrieval**: Vector database (Chroma) with Zhipu embeddings
- **Cross-company analysis**: Sector-level organization supporting comparative research
- **Investment research workflows**: Optimized for biotech/healthcare analyst use cases

## Design Rationale

### Core Requirements

1. **Multi-use data access**:
   - Manual review by analysts (readable transcripts)
   - AI semantic search ("find all PD-1 catalysts in 2026")
   - Structured queries ("compare revenue growth >30%")
   - Knowledge graph potential (company relationships)

2. **Medical/biotech specificity**:
   - Asset-indication level granularity (not just "pipeline update")
   - Catalyst tracking (dates, types, commercial impact)
   - Financial metrics decomposed to individual items
   - Q&A themes categorized by issue

3. **Scalability**:
   - 100+ companies across sectors
   - Years of historical data
   - Efficient incremental updates

### Chosen Architecture: Hybrid Storage (方案2)

**Why not centralized vector-only?**
- Single Chroma collection doesn't scale to 100+ companies
- Updating one company would require re-indexing entire collection
- No human-readable source of truth

**Why not full knowledge graph?**
- Complexity overhead (Neo4j stack)
- Entity extraction pipeline not needed for MVP
- Can be built later from structured.json if needed

**Hybrid approach benefits**:
- Files provide human readability + Git version control
- Sector-sharded Chroma collections isolate updates
- Structured JSON enables SQL-style queries
- Incremental: vectorize only when needed

## Architecture Overview

### Directory Structure

```
data/{sector}/{ticker}/
└─�� earnings/
    ├── {date}_{period}/              # e.g., 2026-03-26_FY2025
    │   ├── transcript.md             # Human-readable source
    │   ├── structured.json           # Investment-grade structured data
    │   ├── paragraphs.jsonl          # Asset-indication level chunks
    │   ├── metadata.json             # Meeting metadata
    │   ├── reports/
    │   │   ├── flash/                # Quick commentary
    │   │   │   ├── cn.docx
    │   │   │   └── en.docx
    │   │   └── formal/               # Full earnings reports
    │   │       ├── cn.docx
    │   │       └── en.docx
    │   └── media/
    │       └── call_audio.mp3        # Optional recordings
    └── .chroma_index.json            # Vectorization tracking

.chroma/                              # Vector database
├── healthcare_earnings/              # Sector-level collections
├── automotive_earnings/
└── tmt_earnings/
```

### File Format Specifications

#### 1. transcript.md

Markdown format for human readability. Structure:

```markdown
# {Company} ({Ticker}) {Period} 业绩发布会
**日期**: YYYY-MM-DD
**时间**: HH:MM HKT
**语言**: 中文/English

## Management Presentation
### 业绩亮点
[Content organized by theme]

### 研发进展
[Pipeline updates by asset]

## Q&A Session
**Q1 (Analyst - Firm)**: Question text
**A (Speaker)**: Answer text

## Key Takeaways
1. Bullet points
```

#### 2. structured.json

Investment-grade structured extraction. Key sections:

```json
{
  "metadata": {...},
  "financials": {
    "revenue": {
      "value": 850000000,
      "currency": "CNY",
      "yoy_growth": 0.32,
      "vs_consensus": 0.03,
      "breakdown": {"product_a": {...}}
    },
    "gross_margin": {...},
    "rd_expense": {...}
  },
  "guidance": {
    "fy2026": {
      "revenue": {"low": X, "high": Y},
      "management_tone": "conservative",
      "our_view": "likely to exceed"
    }
  },
  "pipeline": [
    {
      "asset": "Drug Name",
      "asset_en": "English Name",
      "target": "PD-1",
      "modality": "mAb",
      "indications": [
        {
          "indication": "Nasopharyngeal carcinoma 1L",
          "stage": "Phase III",
          "expected_readout": "2026-Q2",
          "readout_type": "top-line",
          "market_size_cny": 3000000000,
          "peak_sales_potential_cny": 500000000,
          "commercial_impact": "high",
          "new_info_this_call": true,
          "prior_status": "Phase III enrolling",
          "change": "Enrollment complete, awaiting data"
        }
      ]
    }
  ],
  "catalysts": [
    {
      "date": "2026-Q2",
      "type": "clinical_data",
      "asset": "Drug Name",
      "indication": "Indication",
      "event": "Phase III top-line data",
      "importance": "high",
      "potential_impact": "Description"
    }
  ],
  "qa_themes": [
    {
      "theme": "pricing_strategy",
      "key_takeaway": "Summary",
      "management_confidence": "high",
      "analyst_concern_level": "medium",
      "our_view": "Assessment"
    }
  ],
  "key_risks": [...],
  "our_takeaways": [...]
}
```

#### 3. paragraphs.jsonl

One JSON object per line, each representing a semantic chunk at **asset-indication-catalyst level** (NOT just topic level).

```jsonl
{"id": "1801HK_FY2025_asset_tyvyt_npc", "type": "pipeline_update", "asset": "达伯舒", "asset_en": "Tyvyt", "target": "PD-1", "indication": "鼻咽癌一线", "stage": "Phase III", "catalyst_date": "2026-Q2", "catalyst_type": "top-line_data", "commercial_impact": "high", "new_info": true, "text": "达伯舒在鼻咽癌一线治疗的III期临床试验进展顺利...", "metadata": {"ticker": "1801.HK", "date": "2026-03-26", "speaker": "CEO"}}
```

**Key metadata fields**:
- **Common**: `ticker`, `date`, `period`, `type`, `sector`
- **Pipeline**: `asset`, `asset_en`, `target`, `indication`, `stage`, `catalyst_date`, `commercial_impact`, `new_info`
- **Financial**: `metric` (revenue, gross_margin, etc.)
- **Q&A**: `issue` (pricing_strategy, reimbursement, etc.)

#### 4. metadata.json

Meeting logistics and generated outputs tracking:

```json
{
  "event": {
    "date": "2026-03-26",
    "time": "16:30-17:30 HKT",
    "type": "earnings_call",
    "period": "FY2025",
    "language": "中文（英文同传）"
  },
  "participants": {
    "company": [{"name": "李博士", "title": "CEO"}],
    "analysts": [{"name": "张进", "firm": "Morgan Stanley"}]
  },
  "recording": {
    "audio_file": "media/call_audio.mp3",
    "duration_minutes": 60
  },
  "reports_generated": {
    "flash": {...},
    "formal": {...}
  }
}
```

### Vector Database Design

**Collection Strategy**: Sector-level sharding

```
.chroma/
├── healthcare_earnings/    # 30+ companies
├── automotive_earnings/    # 18 companies
├── tmt_earnings/           # 30+ companies
├── consumer_earnings/
└── ...
```

**Why sector-sharded?**
- Healthcare updates don't trigger automotive re-indexing
- Smaller collection size improves query performance
- Aligns with analyst coverage structure

**Embedding Model**: Zhipu AI (中文优化，支持长文本)

**Chunk Metadata** (for Chroma filtering):

```python
{
    "id": "1801HK_FY2025_asset_tyvyt_npc",
    "ticker": "1801.HK",
    "company_cn": "信达生物",
    "date": "2026-03-26",
    "period": "FY2025",
    "type": "pipeline_update",
    "sector": "healthcare",

    # Asset-specific (if applicable)
    "asset": "达伯舒",
    "target": "PD-1",
    "indication": "鼻咽癌一线",
    "stage": "Phase III",
    "catalyst_date": "2026-Q2",
    "commercial_impact": "high",

    # Or Financial-specific
    "metric": "revenue",

    # Or Q&A-specific
    "issue": "pricing_strategy",

    "new_info": true,
    "language": "zh"
}
```

### Query Patterns

**Scenario A: Cross-company asset comparison**
```python
# "Find all PD-1 assets with 2026 catalysts"
collection.query(
    query_texts=["PD-1 临床进展 催化剂"],
    where={
        "$and": [
            {"type": "pipeline_update"},
            {"target": "PD-1"},
            {"catalyst_date": {"$gte": "2026-01-01"}}
        ]
    }
)
```

**Scenario B: Single company historical tracking**
```python
# "信达生物's historical stance on reimbursement"
collection.query(
    query_texts=["医保谈判 定价策略"],
    where={
        "$and": [
            {"ticker": "1801.HK"},
            {"type": "qa_issue"},
            {"issue": "pricing_strategy"}
        ]
    }
)
```

**Scenario C: Hybrid query (vector + structured)**
```python
# "High-growth companies' revenue drivers"
# Step 1: Filter from structured.json
high_growth = [t for t in tickers if growth[t] > 0.3]

# Step 2: Vector search for drivers
collection.query(
    query_texts=["收入增长 驱动因素"],
    where={"ticker": {"$in": high_growth}}
)
```

## Workflow Integration

### End-to-End Flow

```
业绩会发生
    ↓
记录 transcript.md (manual or automated transcription)
    ↓
运行 process_earnings.py
    ├── 提取 → structured.json
    ├── 分段 → paragraphs.jsonl
    └── 向量化 → Chroma + .chroma_index.json
    ↓
生成报告 (via /earnings or /cmsi-flash skills)
    ├── reports/flash/cn.docx, en.docx
    └── reports/formal/cn.docx, en.docx
    ↓
更新 earnings_calendar_data.json (mark completed)
```

### Incremental Updates

**New earnings call**: Create new `{date}_{period}/` folder, vectorize only new chunks

**Correction**: Edit `transcript.md` → re-run `process_earnings.py` → script detects change via `.chroma_index.json`, deletes old vectors, adds new ones

**Index tracking** (`.chroma_index.json`):
```json
{
  "2026-03-26_FY2025": {
    "indexed_at": "2026-03-26T20:00:00",
    "chunk_count": 42,
    "collection": "healthcare_earnings",
    "status": "completed"
  }
}
```

### Skill Integration

**Existing `/earnings` skill**: After generating `.docx` files, automatically save to `reports/formal/` and trigger vectorization

**New extraction script**: `scripts/process_earnings.py` handles transcript → structured.json → paragraphs.jsonl → Chroma pipeline

## Data Governance

### Validation

**Required files check**:
- `transcript.md` must exist
- `structured.json` must have: metadata, financials, pipeline sections
- `paragraphs.jsonl` must have: id, type, text, metadata per line

**Automated validation**: `scripts/validate_earnings.py` runs on commit hook

### Backup Strategy

**Git tracking**:
- ✅ Track: `transcript.md`, `structured.json`, `metadata.json`
- ❌ Don't track: `.docx` files (too large), `media/*.mp3` (use Git LFS), `.chroma/` (too large)

**Chroma backup**:
```bash
# Export to JSON (weekly cron)
python scripts/backup_chroma.py --output backups/chroma_backup_$(date +%Y-%m-%d).json

# Restore from backup
python scripts/restore_chroma.py --input backups/chroma_backup_2026-03-20.json
```

### Archival

**Old earnings** (optional, after 3+ years):
- Move `data/{sector}/{ticker}/earnings/{old_date}/` to `archive/`
- Remove corresponding vectors from Chroma
- Keep `structured.json` for historical comparisons

## Implementation Priority

### Phase 1: Core Infrastructure (MVP)
1. Directory structure setup
2. `transcript.md` template
3. Manual creation of first `structured.json` example
4. Basic Chroma vectorization script

### Phase 2: Automation
5. `process_earnings.py` (transcript → structured.json extraction)
6. `paragraphs.jsonl` generation
7. Automated vectorization pipeline
8. `.chroma_index.json` tracking

### Phase 3: Integration
9. Update `/earnings` skill to save to new structure
10. Query interface for Chroma
11. Validation scripts
12. Backup/restore tools

### Phase 4: Optimization
13. Cross-sector query wrapper
14. Dashboard/UI for vector search (optional)
15. Knowledge graph layer (future)

## Success Criteria

**Functional**:
- ✅ Store 5 sample earnings calls with full metadata
- ✅ Vector search returns relevant asset-indication chunks
- ✅ Structured.json supports financial comparisons
- ✅ Skills integration works seamlessly

**Performance**:
- ✅ Query latency < 2 seconds for typical searches
- ✅ Incremental update < 30 seconds per earnings call
- ✅ Storage < 100MB per company (excluding media)

**Usability**:
- ✅ Analysts can read `transcript.md` without training
- ✅ Git diffs show meaningful changes
- ✅ Query examples documented for common use cases

## Appendix: Example Use Cases

### Use Case 1: Pre-earnings Prep
"Review 信达生物's last 3 earnings calls for management tone on reimbursement"

**Query**: Filter by ticker + type:qa_issue + issue:pricing_strategy, sort by date

### Use Case 2: Catalyst Calendar
"List all Phase III readouts in healthcare for 2026"

**Query**: Filter by sector:healthcare + type:pipeline_update + stage:Phase III + catalyst_date:2026-*

### Use Case 3: Competitive Intelligence
"Compare ADC pipeline progress across all biotechs"

**Query**: Filter by modality:ADC + type:pipeline_update, aggregate by company

### Use Case 4: Investment Thesis Update
"Has management tone on guidance become more conservative over time?"

**Query**: Structured.json analysis: extract `guidance.management_tone` across periods, plot trend

---

**Document Status**: ✅ Approved 2026-03-20
**Next Step**: Create implementation plan via `/superpowers:writing-plans`
