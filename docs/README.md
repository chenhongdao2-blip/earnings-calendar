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
├── healthcare/          # Pharma, biotech, medical devices (28 companies)
├── consumer/            # Food, retail, apparel, home appliances (20 companies)
├── automotive/          # Auto OEMs, parts, autonomous driving (18 companies)
├── tmt/                 # Tech, media, telecom, education (32 companies)
├── financials/          # Banking and financial services (1 company)
├── energy/              # Coal, oil & gas, energy resources (1 company)
├── industrials/         # Solar, shipping, manufacturing (2 companies)
├── real_estate/         # Property management and development (1 company)
└── others/              # A-share and unclassified stocks (7 companies)
```

**Total: 110 companies** across 9 sectors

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

### Healthcare (28 companies)
Pharma, biotech, medical devices, healthcare IT
- **US**: VEEV (Veeva Systems), HCM (Hutchmed), LLY (Eli Lilly), NVS (Novartis), ISRG (Intuitive Surgical)
- **HK**: 1801HK (Innovent Biologics - 信达生物), 241HK (阿里健康), 2506HK (讯飞医疗), 2661HK (轻松健康), and 24 more

### Consumer (20 companies)
Food & beverage, retail, apparel, home appliances
- **HK**: 0300HK (Midea Group - 美的集团), 1876HK (百威亚太), 2020HK (安踏体育), 2331HK (李宁), 3998HK (Bosideng - 波司登), 6690HK (Haier Smarthome - 海尔智家), and 14 more

### Automotive (18 companies)
Auto OEMs, parts, autonomous driving
- **HK**: 1211HK (比亚迪股份), 2015HK (理想汽车), 175HK (吉利汽车), 2333HK (长城汽车), 425HK (敏实集团), and 8 more
- **US**: TSLA (特斯拉), HSAI (禾赛科技), PONY (小马智行)

### TMT (32 companies)
Technology, media, telecom, education
- **US**: META, NFLX (Netflix), DUOL (多邻国), EDU (新东方), DAO (有道), and 7 more
- **HK**: 700HK (腾讯控股), 9888HK (百度), 1024HK (快手), 9618HK (京东), and 18 more

### Financials (1 company)
Banking and financial services
- **HK**: 3968HK (CM Bank - 招商银行)

### Energy (1 company)
Coal, oil & gas, energy resources
- **HK**: 1088HK (China Shenhua - 中国神华)

### Industrials (2 companies)
Solar, shipping, manufacturing
- **HK**: 0968HK (Xinyi Solar - 信义光能), 1919HK (COSCO Ship Hold - 中远海控)

### Real Estate (1 company)
Property management and development
- **HK**: 1209HK (China Resources Mixc - 华润万象生活)

### Others (7 companies)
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
