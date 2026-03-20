# Charts Organization Strategy

## Directory Structure

### Central Charts (`/charts/`)
- **Purpose:** Shared reference charts used across multiple reports and analyses
- **Contents:** 61 PNG files (5.9MB)
- **Naming:** `{ticker}_{chart_type}_{language}.png`
  - Example: `0300hk_relative_performance_cn.png`, `veev_stock_price.png`
- **Use case:** Pre-generated charts for quick reference, NDR calendars, comparative analyses

### Company-Specific Charts (`data/{sector}/{ticker}/charts/`)
- **Purpose:** Output charts generated during earnings report creation
- **Contents:** Company-specific analytical charts (EPS trends, revenue trends, relative performance)
- **Naming:** `{ticker}_{chart_type}.png`
  - Example: `2005_revenue_trend.png`, `2005_relative_performance_en.png`
- **Use case:** Charts embedded in earnings flash notes and detailed reports

## Key Findings

✅ **No duplication detected** - Central and per-company charts serve different purposes:
- Central charts = Shared reference library
- Company charts = Report-specific outputs

✅ **Current organization is correct** - No changes needed

## Best Practices

1. **Central charts/** - Store only charts used across multiple companies or reports
2. **Company charts/** - Generate during earnings processing, kept with company data
3. **Archive cleanup** - Old iteration charts already archived in `archive/veev_iterations/`

## Chart Generation Workflow

1. Earnings processing generates company-specific charts in `data/{sector}/{ticker}/charts/`
2. Charts are embedded in .docx reports
3. Central charts/ provides quick reference for comparative analysis
4. NDR calendars may use central charts for event visualization
