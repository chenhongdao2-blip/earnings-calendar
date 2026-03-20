# CMSI Earnings-Output Workspace

## Overview

Multi-sector financial research workspace for CMSI (China Merchants Securities International) teams covering:
- **Healthcare Team** - Pharma, biotech, medical devices
- **Consumer Team (黄铭谦)** - Food, retail, restaurants, home appliances
- **Automotive Team** - Auto OEMs, parts, autonomous driving

This workspace supports earnings analysis, NDR (Non-Deal Roadshow) calendar management, dividend announcements, and flash commentary generation.

---

## Directory Structure

### Sector Calendars
```
healthcare_ndr/          # Healthcare NDR calendar and data
consumer_ndr/            # Consumer NDR calendar and data
automotive_ndr/          # Automotive NDR calendar and data
*_earnings/              # Earnings calendars by sector
```

### Data Organization
```
data/
├── healthcare/          # VEEV, HCM, LLY, NVS, ISRG, 1801HK (6 companies)
├── consumer/            # 0300HK, 3998HK, 6690HK (3 HK stocks)
├── financials/          # 3968HK (1 HK stock)
├── energy/              # 1088HK (1 HK stock)
├── industrials/         # 0968HK, 1919HK (2 HK stocks)
├── real_estate/         # 1209HK (1 HK stock)
├── automotive/          # (empty, ready for additions)
└── others/              # A-share and unclassified stocks (7 companies)
```

**Backward compatibility:** Symlinks `data_TICKER/` point to new sector locations.

Example:
- `data_VEEV/` → `data/healthcare/VEEV/`
- `data_0300HK/` → `data/consumer/0300HK/`

### Reports
```
reports/
├── earnings/            # Bilingual earnings flash notes (CN+EN)
├── dividend/            # Dividend announcement reports
└── flash/               # Quick market commentary
```

### Shared Resources
```
templates/               # Report templates (61MB)
charts/                  # Shared reference charts (61 files, 5.9MB)
archive/                 # Historical versions and iterations
  └── veev_iterations/   # VEEV report development history
```

---

## Data Schema

Each company directory (`data/{sector}/{ticker}/`) follows a standardized schema:

**Core files:**
- `metadata.json` - Company info (ticker, market, names)
- `quote.json` - Latest price and market cap
- `fundamentals.json` - Financial ratios (PE, PB, margins, ROE)
- `kline.json` - Historical OHLCV price data
- `benchmark_kline.json` - Index comparison data

**Optional files:**
- `shareholders.json` - Ownership structure
- `analysis.json` - Financial analysis and DCF models
- `flash_analysis.json` - Quick earnings commentary
- `charts/` - Generated PNG charts for reports

See [`data_schema.md`](./data_schema.md) for detailed JSON structure.

---

## Workflows

### NDR Calendar Generation
Each sector has its own NDR calendar:
- `healthcare_ndr/healthcare_ndr_calendar.py` - Generates HTML calendar with event cards
- `consumer_ndr/consumer_ndr_calendar.py` - Consumer sector events
- `automotive_ndr/automotive_ndr.py` - Automotive sector events

**Inputs:** JSON data files with event details (date, company, event type, location)
**Outputs:** HTML calendar + PNG screenshot

See individual `*_ndr/README.md` files for sector-specific details.

### Earnings Report Generation
Bilingual (CN+EN) earnings flash notes using:
- Skills: `~/.claude/skills/earnings/` or `~/.claude/skills/cmsi_earnings/`
- Templates: `templates/` directory
- Data: `data/{sector}/{ticker}/` company files

**Workflow:**
1. Collect financial data (earnings, fundamentals, kline)
2. Generate analysis and DCF valuation
3. Create charts (EPS trend, revenue trend, relative performance)
4. Populate Word templates with bilingual content
5. Output to `reports/earnings/`

### Dividend & Flash Reports
Similar workflow using sector-specific templates and data.

See [`workflows/README.md`](./workflows/README.md) for detailed documentation.

---

## Skills

### NDR Calendar Skill
**Location:** `~/.claude/skills/ndr-calendar/` (planned Phase 5)
**Purpose:** Parameterized calendar generator supporting all sectors
**Status:** To be consolidated from 4 existing scripts

### Earnings Calendar Skill
**Location:** `~/.claude/skills/earnings-calendar/` (planned Phase 6)
**Purpose:** Unified earnings calendar generation
**Status:** To be consolidated from 3 existing scripts

### Active Skills
- `/earnings` - Generate bilingual earnings summary
- `/cmsi_earnings` - CMSI house format earnings
- `/cmsi-flash` - Flash commentary generation
- `/docx` - Word document manipulation

---

## Market Identifiers

- **US stocks:** `TICKER` (e.g., VEEV, LLY, HCM)
- **HK stocks:** `NNNNHK` (e.g., 0300HK, 9858HK, 6690HK)
- **CN A-shares:** `NNNN` (e.g., 2005, 1801, 3692)

---

## Sector Classifications

### Healthcare
Pharma, biotech, medical devices, healthcare IT
- **US**: VEEV (Veeva Systems), HCM (Hutchmed), LLY (Eli Lilly), NVS (Novartis), ISRG (Intuitive Surgical)
- **HK**: 1801HK (Innovent Biologics - 信达生物)

### Consumer
Food & beverage, retail, apparel, home appliances
- **HK**: 0300HK (Midea Group - 美的集团), 3998HK (Bosideng - 波司登), 6690HK (Haier Smarthome - 海尔智家)

### Financials
Banking and financial services
- **HK**: 3968HK (CM Bank - 招商银行)

### Energy
Coal, oil & gas, energy resources
- **HK**: 1088HK (China Shenhua - 中国神华)

### Industrials
Solar, shipping, manufacturing
- **HK**: 0968HK (Xinyi Solar - 信义光能), 1919HK (COSCO Ship Hold - 中远海控)

### Real Estate
Property management and development
- **HK**: 1209HK (China Resources Mixc - 华润万象生活)

### Automotive
Auto OEMs, parts, autonomous driving
- (To be added)

### Others
A-share stocks and unclassified companies
- **A-share**: 0013, 1177, 1801, 2005, 2256, 3692, VEEV1

---

## Quick Reference

### Find Company Data
```bash
# By ticker (works with both old and new paths)
ls data_VEEV/
ls data/healthcare/VEEV/

# By sector
ls data/healthcare/
ls data/consumer/
```

### Generate Calendar
```bash
cd healthcare_ndr
python healthcare_ndr_calendar.py
```

### Generate Earnings Report
Use Claude Code skills:
```
/earnings VEEV
/cmsi_earnings HCM
```

---

## Maintenance

### Adding New Companies
1. Create directory: `data/{sector}/{TICKER}/`
2. Add core JSON files (metadata, quote, fundamentals, kline)
3. Optional: Create symlink `data_TICKER` for compatibility

### Archive Old Iterations
Move to `archive/` with descriptive subdirectory name.

### Update Documentation
Keep `docs/` in sync with structural changes.

---

## Version History

- **2026-03-20 Phase 1-4:** Reorganized directory structure, consolidated data by sector, documented charts and data schema
- **Pre-2026-03:** Iterative development, multiple VEEV report versions

---

## Contact

For questions about this workspace:
- Healthcare: Contact Healthcare Team
- Consumer: 黄铭谦 (Consumer Team Lead)
- Automotive: Contact Automotive Team
