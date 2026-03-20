# Data Schema Documentation

## Overview

This document describes the JSON file structure used in `data/{sector}/{ticker}/` directories.

---

## Directory Structure

Each company directory follows this layout:

```
data/{sector}/{ticker}/
├── metadata.json           # Company basic info
├── quote.json              # Latest price data
├── fundamentals.json       # Financial ratios
├── kline.json             # Historical OHLCV data
├── benchmark_kline.json   # Index comparison data
├── shareholders.json      # Ownership structure (optional)
├── analysis.json          # Financial analysis (optional)
├── flash_analysis.json    # Quick commentary (optional)
├── dcf_data.json          # DCF valuation (optional)
└── charts/                # Generated charts (optional)
    ├── {ticker}_stock_price.png
    ├── {ticker}_relative_performance_cn.png
    ├── {ticker}_eps_trend.png
    └── ...
```

---

## Core Files (Always Present)

### metadata.json

Company identification and basic information.

```json
{
  "ticker": "VEEV",
  "market": "us",
  "company_cn": "威文系统",
  "company_en": "Veeva Systems",
  "sector": "healthcare",
  "industry": "Healthcare Technology"
}
```

**Fields:**
- `ticker` (string): Stock ticker symbol
- `market` (string): Market identifier - `"us"`, `"hk"`, or `"cn"`
- `company_cn` (string): Chinese company name
- `company_en` (string): English company name
- `sector` (string, optional): Sector classification
- `industry` (string, optional): Industry classification

---

### quote.json

Latest market data and pricing information.

```json
{
  "price": 200.50,
  "market_cap": 35000000000,
  "currency": "USD",
  "date": "2026-03-20",
  "change": 2.5,
  "change_percent": 1.26,
  "volume": 1250000,
  "turnover": 250625000
}
```

**Fields:**
- `price` (number): Current stock price
- `market_cap` (number): Market capitalization in base currency
- `currency` (string): Currency code (USD, HKD, CNY)
- `date` (string): Quote date (YYYY-MM-DD format)
- `change` (number, optional): Price change from previous close
- `change_percent` (number, optional): Percentage change
- `volume` (number, optional): Trading volume
- `turnover` (number, optional): Trading turnover amount

---

### fundamentals.json

Financial ratios and valuation metrics.

```json
{
  "pe_ratio": 45.2,
  "pb_ratio": 8.5,
  "ps_ratio": 12.3,
  "gross_margin": 0.72,
  "operating_margin": 0.35,
  "net_margin": 0.28,
  "roe": 0.18,
  "roa": 0.12,
  "debt_to_equity": 0.15,
  "current_ratio": 2.5,
  "quick_ratio": 2.3,
  "dividend_yield": 0.0,
  "payout_ratio": 0.0,
  "date": "2026-03-20"
}
```

**Fields:**
- `pe_ratio` (number): Price-to-Earnings ratio (TTM)
- `pb_ratio` (number): Price-to-Book ratio
- `ps_ratio` (number): Price-to-Sales ratio
- `gross_margin` (number): Gross profit margin (decimal, 0.72 = 72%)
- `operating_margin` (number): Operating margin
- `net_margin` (number): Net profit margin
- `roe` (number): Return on Equity (decimal)
- `roa` (number): Return on Assets (decimal)
- `debt_to_equity` (number): Debt-to-Equity ratio
- `current_ratio` (number): Current assets / Current liabilities
- `quick_ratio` (number): (Current assets - Inventory) / Current liabilities
- `dividend_yield` (number): Annual dividend yield (decimal)
- `payout_ratio` (number): Dividend payout ratio (decimal)
- `date` (string): Data date (YYYY-MM-DD)

---

### kline.json

Historical OHLCV (Open-High-Low-Close-Volume) price data.

```json
{
  "ticker": "VEEV",
  "data": [
    {
      "date": "2025-01-02",
      "open": 195.50,
      "high": 198.75,
      "low": 194.20,
      "close": 197.30,
      "volume": 1500000,
      "adj_close": 197.30
    },
    {
      "date": "2025-01-03",
      "open": 197.50,
      "high": 200.10,
      "low": 196.80,
      "close": 199.45,
      "volume": 1680000,
      "adj_close": 199.45
    }
  ]
}
```

**Fields:**
- `ticker` (string): Stock ticker
- `data` (array): Daily price records
  - `date` (string): Trading date (YYYY-MM-DD)
  - `open` (number): Opening price
  - `high` (number): Highest price
  - `low` (number): Lowest price
  - `close` (number): Closing price
  - `volume` (number): Trading volume
  - `adj_close` (number): Adjusted closing price (for splits/dividends)

**Typical size:** ~40-50KB for 1 year of daily data

---

### benchmark_kline.json

Index comparison data for relative performance analysis.

```json
{
  "ticker": "^HSI",
  "name": "Hang Seng Index",
  "data": [
    {
      "date": "2025-01-02",
      "open": 18500.0,
      "high": 18650.5,
      "low": 18450.2,
      "close": 18600.3,
      "volume": 0,
      "adj_close": 18600.3
    }
  ]
}
```

**Structure:** Same as `kline.json`, but for benchmark index
**Common benchmarks:**
- US stocks: `^GSPC` (S&P 500), `^DJI` (Dow Jones)
- HK stocks: `^HSI` (Hang Seng Index)
- CN stocks: `000001.SS` (Shanghai Composite)

---

## Optional Files

### shareholders.json

Ownership structure and major shareholders.

```json
{
  "ticker": "VEEV",
  "date": "2025-12-31",
  "total_shares": 175000000,
  "float_shares": 150000000,
  "major_shareholders": [
    {
      "name_en": "Vanguard Group Inc",
      "name_cn": "先锋集团",
      "shares": 15000000,
      "percentage": 8.57,
      "type": "institutional"
    },
    {
      "name_en": "BlackRock Inc",
      "name_cn": "贝莱德",
      "shares": 12000000,
      "percentage": 6.86,
      "type": "institutional"
    }
  ],
  "institutional_percentage": 85.5,
  "insider_percentage": 5.2,
  "public_percentage": 9.3
}
```

**Fields:**
- `ticker` (string): Stock ticker
- `date` (string): Data date (typically quarter-end)
- `total_shares` (number): Total outstanding shares
- `float_shares` (number): Publicly tradable shares
- `major_shareholders` (array): Top shareholders
  - `name_en` (string): English name
  - `name_cn` (string): Chinese name
  - `shares` (number): Number of shares held
  - `percentage` (number): Ownership percentage
  - `type` (string): `"institutional"`, `"insider"`, `"public"`
- `institutional_percentage` (number): Total institutional ownership
- `insider_percentage` (number): Total insider ownership
- `public_percentage` (number): Public ownership

---

### analysis.json

Financial analysis, forecasts, and DCF valuation models.

```json
{
  "ticker": "VEEV",
  "date": "2026-03-20",
  "analyst": "CMSI Healthcare Team",
  "revenue_forecast": {
    "2024": 2500000000,
    "2025": 2750000000,
    "2026": 3025000000,
    "2027": 3327500000
  },
  "eps_forecast": {
    "2024": 5.20,
    "2025": 5.85,
    "2026": 6.55,
    "2027": 7.30
  },
  "dcf": {
    "wacc": 0.095,
    "terminal_growth": 0.03,
    "fair_value": 215.00,
    "upside_percent": 7.2
  },
  "investment_thesis": {
    "cn": "云端生命科学软件领导者...",
    "en": "Leading cloud-based life sciences software provider..."
  }
}
```

**Fields:** Flexible structure based on analysis needs

---

### flash_analysis.json

Quick earnings commentary for flash notes.

```json
{
  "ticker": "VEEV",
  "date": "2026-03-06",
  "quarter": "Q4 2025",
  "highlights_cn": [
    "收入同比增长15%，达到7.5亿美元",
    "订阅收入增长稳健，占总收入85%",
    "经调整EPS为1.55美元，超预期"
  ],
  "highlights_en": [
    "Revenue up 15% YoY to $750M",
    "Subscription revenue solid at 85% of total",
    "Adjusted EPS $1.55, beat expectations"
  ],
  "outlook_cn": "管理层维持全年指引...",
  "outlook_en": "Management maintains full-year guidance..."
}
```

**Fields:** Bilingual content for quick report generation

---

### dcf_data.json

Detailed DCF (Discounted Cash Flow) model data.

```json
{
  "ticker": "VEEV",
  "date": "2026-03-20",
  "assumptions": {
    "wacc": 0.095,
    "terminal_growth": 0.03,
    "tax_rate": 0.21,
    "forecast_years": 5
  },
  "free_cash_flow": {
    "2026": 450000000,
    "2027": 495000000,
    "2028": 544500000,
    "2029": 598950000,
    "2030": 658845000
  },
  "terminal_value": 12000000000,
  "enterprise_value": 10500000000,
  "equity_value": 10200000000,
  "shares_outstanding": 175000000,
  "fair_value_per_share": 215.00
}
```

---

## File Size Guidelines

| File Type | Typical Size | Notes |
|-----------|--------------|-------|
| metadata.json | < 1KB | Minimal company info |
| quote.json | < 1KB | Latest market data |
| fundamentals.json | < 5KB | Financial ratios |
| kline.json | 30-50KB | 1 year of daily data |
| benchmark_kline.json | 30-50KB | 1 year of index data |
| shareholders.json | 5-20KB | Ownership structure |
| analysis.json | 10-100KB | Depends on detail level |
| flash_analysis.json | 2-10KB | Brief commentary |
| dcf_data.json | 5-20KB | Model assumptions |
| charts/ directory | 1-5MB | 5-10 PNG files |

---

## Market Identifiers

### US Stocks
**Format:** `TICKER` (e.g., VEEV, LLY, HCM)
**Market field:** `"us"`
**Currency:** USD
**Benchmark:** `^GSPC` (S&P 500) or `^DJI` (Dow Jones)

### Hong Kong Stocks
**Format:** `NNNNHK` (e.g., 0300HK, 9858HK, 6690HK)
**Market field:** `"hk"`
**Currency:** HKD
**Benchmark:** `^HSI` (Hang Seng Index)

### China A-Shares
**Format:** `NNNN` (e.g., 2005, 1801, 3692)
**Market field:** `"cn"`
**Currency:** CNY
**Benchmark:** `000001.SS` (Shanghai Composite) or `399001.SZ` (Shenzhen Component)

---

## Sector Classification

Data is organized by sector in `data/{sector}/`:

- **healthcare/** - Pharma, biotech, medical devices, healthcare IT (28 companies)
- **consumer/** - Food & beverage, retail, apparel, home appliances (20 companies)
- **automotive/** - Auto OEMs, parts, autonomous driving (18 companies)
- **tmt/** - Technology, media, telecom, education (32 companies)
- **financials/** - Banking and financial services (1 company)
- **energy/** - Coal, oil & gas, energy resources (1 company)
- **industrials/** - Solar, shipping, manufacturing (2 companies)
- **real_estate/** - Property management and development (1 company)
- **others/** - A-share stocks and unclassified companies (7 companies)

**Total: 110 companies across 9 sectors**

---

## Data Update Workflow

1. **Collect** - Fetch latest data from financial APIs (yfinance, iFind, etc.)
2. **Validate** - Check data completeness and consistency
3. **Transform** - Convert to standardized JSON schema
4. **Store** - Write to `data/{sector}/{ticker}/` with proper naming
5. **Generate** - Create charts and analysis as needed
6. **Archive** - Backup previous versions if doing major updates

---

## Best Practices

### File Naming
- Use lowercase for file types: `metadata.json`, `kline.json`
- Use snake_case for multi-word files: `benchmark_kline.json`, `flash_analysis.json`
- Chart naming: `{ticker}_{chart_type}_{language}.png`

### JSON Structure
- Use consistent field names across all companies
- Store numbers as numbers, not strings (except dates)
- Use ISO 8601 date format: `YYYY-MM-DD`
- Use decimal format for percentages (0.72 = 72%)
- Include `date` field for data freshness tracking

### Data Freshness
- Update `quote.json` daily
- Update `fundamentals.json` quarterly (after earnings)
- Update `kline.json` weekly or before report generation
- Update `shareholders.json` quarterly
- Regenerate `analysis.json` before each major report

---

## Error Handling

Missing files should not break report generation. Implement fallbacks:
- Missing `quote.json` → Use cached data or manual input
- Missing `fundamentals.json` → Skip ratio analysis section
- Missing `kline.json` → Skip chart generation
- Missing `shareholders.json` → Skip ownership analysis

---

## Future Enhancements

Potential additions to schema:
- `news.json` - Recent news and events
- `competitors.json` - Peer comparison data
- `consensus.json` - Analyst consensus estimates
- `historical_analysis.json` - Archive of past analyses
