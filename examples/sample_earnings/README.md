# Sample Earnings Data

Example earnings call data demonstrating the structure and format.

## 1801.HK - Innovent Biologics (信达生物) - FY2025

See `1801HK_FY2025_example.md` for a complete example transcript.

**Key Features Demonstrated:**
- Bilingual content (Chinese with English terms)
- Financial metrics with comparisons
- Pipeline updates with asset-indication detail
- Q&A with analyst attribution
- Key takeaways

## Creating Your Own

1. Use `scripts/init_earnings.py` to create folder structure
2. Fill `transcript.md` following this format
3. (Phase 2) Run extraction to generate `structured.json` and `paragraphs.jsonl`
4. Vectorize with `scripts/vectorize_earnings.py`
