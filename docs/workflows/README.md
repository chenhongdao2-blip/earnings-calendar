# CMSI Workflow Documentation

This directory contains documentation for key workflows in the CMSI earnings-output workspace.

---

## Calendar Generation Workflows

### NDR Calendar Generation

Non-Deal Roadshow (NDR) calendars are sector-specific HTML calendars showing upcoming investor events.

**Sectors:**
- Healthcare NDR - See `healthcare_ndr/README.md` (6 companies)
- Consumer NDR - See `consumer_ndr/README.md` (3 companies)
- Automotive NDR - See `automotive_ndr/README.md` (0 companies, reserved)
- Other sectors: Financials (1), Energy (1), Industrials (2), Real Estate (1) may share calendars

**Common workflow:**
1. Update JSON data file with event details (date, company, location, event type)
2. Run Python calendar generator script
3. Generate HTML calendar with styled event cards
4. Take PNG screenshot for distribution

**Input format:**
```json
{
  "events": [
    {
      "date": "2026-03-25",
      "company": "Veeva Systems",
      "ticker": "VEEV",
      "event": "NDR Meeting",
      "location": "Hong Kong",
      "market": "US"
    }
  ]
}
```

**Output:**
- HTML calendar: `{sector}_ndr_calendar_YYYY_MM.html`
- PNG screenshot: `{sector}_ndr_calendar_YYYY_MM.png`

**Future:** Will be consolidated into unified NDR calendar skill (`~/.claude/skills/ndr-calendar/`)

---

## Earnings Calendar Generation

Track upcoming earnings announcements across sectors.

**Scripts:**
- `earnings_calendar.py` - Main earnings calendar
- `consumer_earnings/consumer_earnings.py` - Consumer sector
- `automotive_earnings/automotive_earnings.py` - Automotive sector

**Workflow:** (Similar to NDR calendars)
1. Update earnings data JSON
2. Run calendar generator
3. Output HTML + PNG

**Future:** Will be consolidated into unified earnings calendar skill (`~/.claude/skills/earnings-calendar/`)

---

## Report Generation Workflows

### Earnings Flash Note Generation

Generate bilingual (CN+EN) earnings flash notes after quarterly results.

**Skills:**
- `/earnings {TICKER}` - Standard earnings report
- `/cmsi_earnings {TICKER}` - CMSI house format
- `/cmsi-earnings-demo {TICKER}` - Demo version

**Workflow:**

1. **Data Collection**
   ```bash
   # Gather company data
   - metadata.json (company info)
   - quote.json (latest price)
   - fundamentals.json (financial ratios)
   - kline.json (price history)
   - benchmark_kline.json (index for comparison)
   ```

2. **Analysis Generation**
   - Calculate financial metrics
   - Build DCF valuation model (if applicable)
   - Generate investment thesis
   - Store in `analysis.json` and `dcf_data.json`

3. **Chart Generation**
   - Stock price chart
   - Relative performance (CN + EN versions)
   - EPS trend chart
   - Revenue trend chart
   - Store in `data/{sector}/{ticker}/charts/`

4. **Report Population**
   - Load Word template from `templates/`
   - Populate with bilingual content
   - Insert charts
   - Format tables and sections

5. **Output**
   - Save to `reports/earnings/`
   - Naming: `earnings_{TICKER}_YYYY-MM-DD_{CN|EN}.docx`

**Data flow:**
```
data/{sector}/{ticker}/ → analysis → charts → template → reports/earnings/
```

---

### Dividend Announcement Reports

Generate dividend announcement reports for HK stocks.

**Workflow:** (To be documented)
1. Collect dividend data
2. Load dividend template
3. Populate report
4. Output to `reports/dividend/`

**Naming:** `dividend_{TICKER}_YYYY-MM-DD_CN.docx`

---

### Flash Commentary

Quick market commentary for significant events.

**Skill:** `/cmsi-flash {TICKER|EVENT}`

**Workflow:** (To be documented)
1. Identify key event/announcement
2. Gather relevant data
3. Generate brief analysis
4. Store in `flash_analysis.json`
5. Populate flash template
6. Output to `reports/flash/`

**Naming:** `flash_{TICKER|EVENT}_YYYY-MM-DD.docx`

---

## Data Update Workflows

### Company Data Refresh

Regular updates to keep data current.

**Daily:**
- Update `quote.json` (latest price, market cap)

**Weekly:**
- Update `kline.json` (price history)
- Update `benchmark_kline.json` (index data)

**Quarterly (after earnings):**
- Update `fundamentals.json` (financial ratios)
- Update `shareholders.json` (ownership structure)
- Regenerate `analysis.json` (financial analysis)
- Update earnings calendar

**Ad-hoc:**
- `flash_analysis.json` (after significant events)
- `dcf_data.json` (when assumptions change)

---

## Template Management

### Template Structure

Templates are stored in `templates/` directory:
- Earnings flash note templates (CN + EN)
- Dividend announcement templates
- Flash commentary templates
- Chart templates

### Template Updates

When updating templates:
1. Create backup: `templates/archive/{template_name}_{date}.docx`
2. Edit template file
3. Test with sample data
4. Document changes in template changelog
5. Update related skills if field names changed

---

## Automation Opportunities

### Potential Automations

1. **Scheduled Data Updates**
   - Daily quote refresh via cron
   - Weekly kline data sync
   - Quarterly fundamentals update reminder

2. **Calendar Auto-generation**
   - Auto-detect new events from calendar APIs
   - Generate calendars on schedule
   - Email distribution

3. **Report Templates**
   - Auto-fill standard sections
   - Smart chart selection based on data availability
   - Consistent formatting enforcement

4. **Quality Checks**
   - Data freshness validation
   - Completeness checks before report generation
   - Chart resolution verification
   - Template field mapping validation

---

## Best Practices

### File Organization
- Keep raw data in `data/{sector}/{ticker}/`
- Store generated reports in `reports/{type}/`
- Archive old versions in `archive/`

### Naming Conventions
- Use ISO date format: YYYY-MM-DD
- Include ticker in filenames: `earnings_VEEV_2026-03-20_CN.docx`
- Use descriptive names for archived files

### Version Control
- Commit data changes separately from reports
- Use descriptive commit messages
- Tag major releases/versions

### Documentation
- Update README when workflows change
- Document new data fields in `data_schema.md`
- Keep skill documentation current

---

## Troubleshooting

### Common Issues

**Missing data files:**
- Check `data/{sector}/{ticker}/` for required files
- Verify file paths in scripts
- Use fallback/cached data if available

**Chart generation fails:**
- Verify `kline.json` has sufficient data
- Check matplotlib/plotly installation
- Ensure output directory exists

**Template errors:**
- Verify field names match data structure
- Check for missing placeholders
- Validate Word template is not corrupted

**Calendar not rendering:**
- Check JSON syntax in data file
- Verify date formats (YYYY-MM-DD)
- Ensure Chrome/browser installed for screenshots

---

## Future Enhancements

### Planned Improvements

1. **Phase 5:** Consolidate NDR calendar scripts into unified skill
2. **Phase 6:** Consolidate earnings calendar scripts into unified skill
3. **Workflow automation:** Scheduled data updates and calendar generation
4. **Template versioning:** Better tracking of template changes
5. **Data validation:** Pre-generation checks for data completeness
6. **Multi-language support:** Expand beyond CN/EN if needed

---

## Related Documentation

- [Data Schema](../data_schema.md) - JSON structure reference
- [Charts Organization](../CHARTS_ORGANIZATION.md) - Chart strategy
- [Main README](../README.md) - Workspace overview
- Sector-specific: `{sector}_ndr/README.md`, `{sector}_earnings/README.md`
