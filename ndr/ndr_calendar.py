#!/usr/bin/env python3
"""Generate CMSI Internet Team NDR Calendar HTML from JSON data."""

import json
from datetime import datetime, date, timedelta
from collections import defaultdict
from pathlib import Path

# File paths
SCRIPT_DIR = Path(__file__).parent
DATA_FILE = SCRIPT_DIR / "ndr_calendar_data.json"
OUTPUT_HTML = SCRIPT_DIR / "ndr_calendar_2026_03.html"

# Calendar range
CAL_START = date(2026, 3, 1)
CAL_END = date(2026, 3, 31)
TODAY = date.today()

def load_data():
    """Load NDR calendar data from JSON file."""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def expand_date_ranges(data):
    """
    Expand date_range entries into individual date entries.

    For entries with date_range: {start: "2026-03-19", end: "2026-03-21"},
    create a copy for each day (19, 20, 21).
    """
    expanded = []
    for e in data:
        if 'date_range' in e:
            start = datetime.strptime(e['date_range']['start'], '%Y-%m-%d').date()
            end = datetime.strptime(e['date_range']['end'], '%Y-%m-%d').date()
            current = start
            while current <= end:
                expanded.append({
                    **e,
                    'date': current.strftime('%Y-%m-%d'),
                    '_is_expanded': True  # Mark as expanded copy
                })
                current += timedelta(days=1)
        elif 'date' in e:
            # Single-day event
            expanded.append(e)
        else:
            # No date info, skip
            continue
    return expanded

def render_card(e):
    """
    Generate HTML card for a single NDR event.
    Unified style (no coverage distinction), shows contact role.
    """
    ticker = e["ticker"]
    market = e.get("market", "hk")

    # Market flags
    flag_map = {
        "hk": "🇭🇰",
        "cn": "🇨🇳",
        "us": "🇺🇸"
    }
    flag = flag_map.get(market, "")

    contact_role = e.get("contact_role", "")
    role_badge = f'<span class="role-badge">{contact_role}</span>' if contact_role else ""

    return f'''<div class="card">
  <div class="card-head">{flag} <b>{ticker}</b> &nbsp; {e["company_cn"]}</div>
  <div class="card-en">{e["company_en"]}</div>
  <div class="contact-role">{role_badge}</div>
</div>'''

def generate_html(data):
    """Generate complete HTML calendar."""
    # 1. Expand date ranges
    expanded = expand_date_ranges(data)

    # 2. Group by date
    dated = defaultdict(list)
    for e in expanded:
        d = e.get('date')
        if d:
            dated[d].append(e)

    # 3. Sort entries by ticker within each date
    for d in dated:
        dated[d].sort(key=lambda x: x["ticker"])

    # 4. Build calendar weeks (Mon=0)
    cal_start_monday = CAL_START - timedelta(days=CAL_START.weekday())

    weeks = []
    current = cal_start_monday
    while current <= CAL_END:
        week = []
        for i in range(5):  # Only Mon-Fri
            day = current + timedelta(days=i)
            week.append(day)
        weeks.append(week)
        current += timedelta(days=7)

    # 5. Render calendar rows
    rows_html = ""
    for week in weeks:
        rows_html += "<tr>"
        for day in week:
            is_out = day < CAL_START or day > CAL_END
            is_weekend = day.weekday() >= 5
            is_today = day == TODAY

            classes = ["day-cell"]
            if is_out:
                classes.append("out-of-range")
            if is_weekend and not is_out:
                classes.append("weekend")
            if is_today:
                classes.append("today")

            day_str = day.strftime("%Y-%m-%d")
            day_num = "" if is_out else str(day.day)

            cards = ""
            if not is_out and day_str in dated:
                cards = "".join(render_card(e) for e in dated[day_str])

            rows_html += f'''<td class="{' '.join(classes)}">
  <div class="day-num">{day_num}</div>
  <div class="cards">{cards}</div>
</td>'''
        rows_html += "</tr>\n"

    # 6. Count stats
    total_companies = len(set(e['ticker'] for e in data))
    total_events = len(expanded)

    generated_date = TODAY.strftime("%Y-%m-%d")

    # 7. Build complete HTML
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CMSI Internet Team NDR Calendar | March 2026</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  background: #FFFFFF;
  color: #333;
  font-size: 15px;
  line-height: 1.5;
}}
.header {{
  background: linear-gradient(135deg, #2196F3, #1976D2);
  color: #fff;
  padding: 20px 30px;
  text-align: center;
}}
.header h1 {{
  font-size: 26px;
  font-weight: 600;
  letter-spacing: 1px;
  margin-bottom: 4px;
}}
.header h2 {{
  font-size: 18px;
  font-weight: 400;
  opacity: 0.9;
}}
.header .subtitle {{
  font-size: 14px;
  opacity: 0.75;
  margin-top: 2px;
}}
.container {{
  max-width: 1200px;
  margin: 0 auto;
  padding: 16px;
}}
table.calendar {{
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}}
table.calendar thead th {{
  background: #2196F3;
  color: #fff;
  font-weight: 600;
  font-size: 15px;
  padding: 10px 4px;
  text-align: center;
  border: 1px solid #1976D2;
}}
table.calendar td {{
  border: 1px solid #E3F2FD;
  vertical-align: top;
  padding: 6px;
  min-height: 80px;
  height: auto;
}}
.day-cell {{
  position: relative;
}}
.day-cell.out-of-range {{
  background: #F5F5F5;
  opacity: 0.3;
  height: 30px;
  min-height: 30px;
}}
.day-cell.weekend {{
  background: #FAFAFA;
}}
.day-cell.today {{
  border: 2px solid #2196F3;
}}
.day-num {{
  font-size: 18px;
  font-weight: 700;
  color: #333;
  margin-bottom: 4px;
  padding-left: 3px;
}}
.cards {{
  display: flex;
  flex-direction: column;
  gap: 4px;
}}
.card {{
  border-left: 2px solid #2196F3;
  background: #FFFFFF;
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
  padding: 6px 8px;
  border-radius: 4px;
  font-size: 13px;
  transition: transform 0.1s;
}}
.card:hover {{
  transform: translateX(2px);
}}
.card-head {{
  font-size: 14px;
  color: #222;
  word-wrap: break-word;
  line-height: 1.4;
}}
.card-en {{
  font-size: 12px;
  color: #888;
  word-wrap: break-word;
  line-height: 1.3;
}}
.contact-role {{
  margin-top: 4px;
  text-align: center;
}}
.role-badge {{
  background: #E3F2FD;
  color: #1565C0;
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 11px;
  font-weight: 500;
}}
.footer {{
  margin-top: 40px;
  padding: 20px;
  background: #F5F5F5;
  border-top: 2px solid #2196F3;
}}
.footer .team-name {{
  font-size: 20px;
  font-weight: 600;
  color: #1565C0;
  margin-bottom: 16px;
  text-align: center;
}}
.footer .analyst-line {{
  font-size: 16px;
  line-height: 1.6;
  margin-bottom: 8px;
  color: #333;
  text-align: center;
}}
.footer .analyst-line .name {{
  font-weight: 500;
}}
.footer .analyst-line .title {{
  color: #666;
  margin-left: 8px;
}}
.footer .analyst-line .contact {{
  color: #2196F3;
  margin-left: 12px;
}}
.footer .disclaimer {{
  margin-top: 16px;
  font-size: 13px;
  color: #999;
  text-align: center;
  line-height: 1.8;
}}

@media print {{
  body {{ font-size: 11px; }}
  .header {{ padding: 12px 20px; }}
  .header h1 {{ font-size: 18px; }}
  .card {{ box-shadow: none !important; }}
  .card:hover {{ transform: none; }}
  .container {{ padding: 8px; max-width: 100%; }}
  table.calendar td {{ height: auto; min-height: 60px; }}
  @page {{ size: A3 landscape; margin: 10mm; }}
}}
</style>
</head>
<body>

<div class="header">
  <h1>招商证券国际 &nbsp;|&nbsp; CMSI Internet Team</h1>
  <h2>NDR Calendar: March 2026</h2>
  <div class="subtitle">互联网组 NDR 路演日历 &nbsp;&bull;&nbsp; {total_companies} Companies &nbsp;&bull;&nbsp; {total_events} Event Days</div>
</div>

<div class="container">
  <table class="calendar">
    <thead>
      <tr>
        <th>Mon<br><span style="font-weight:400;font-size:11px">周一</span></th>
        <th>Tue<br><span style="font-weight:400;font-size:11px">周二</span></th>
        <th>Wed<br><span style="font-weight:400;font-size:11px">周三</span></th>
        <th>Thu<br><span style="font-weight:400;font-size:11px">周四</span></th>
        <th>Fri<br><span style="font-weight:400;font-size:11px">周五</span></th>
      </tr>
    </thead>
    <tbody>
{rows_html}
    </tbody>
  </table>
</div>

<div class="footer">
  <div class="team-name">CMSI 互联网组</div>
  <div class="analyst-line">
    <span class="name">王腾杰</span>
    <span class="contact">+852 3189 6634</span>
    <span class="contact">tommywong@cmschina.com.hk</span>
  </div>
  <div class="analyst-line">
    <span class="name">李怡珊</span>
    <span class="title">CFA</span>
    <span class="contact">+852 3189 6122</span>
    <span class="contact">crystalli@cmschina.com.hk</span>
  </div>
  <div class="analyst-line">
    <span class="name">张贺楠</span>
    <span class="contact">+852 3189 6751</span>
    <span class="contact">henan.zhang@cmschina.com.hk</span>
  </div>
  <div class="disclaimer">
    Note: NDR dates are subject to change based on company schedules.<br>
    路演日期以公司最终安排为准 &nbsp;|&nbsp; Generated: {generated_date}
  </div>
</div>

</body>
</html>'''
    return html

def main():
    """Main entry point."""
    data = load_data()
    html = generate_html(data)
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ Generated {OUTPUT_HTML.name}")
    print(f"  Companies: {len(set(e['ticker'] for e in data))}")
    print(f"  Total event days: {len(expand_date_ranges(data))}")

if __name__ == "__main__":
    main()
