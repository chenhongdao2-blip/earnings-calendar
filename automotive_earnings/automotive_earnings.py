#!/usr/bin/env python3
"""Generate CMSI Automotive Team Earnings Calendar HTML from JSON data."""

import json
from datetime import datetime, date
from collections import defaultdict

DATA_FILE = "automotive_earnings_data.json"
OUTPUT_HTML = "automotive_earnings_2026_03.html"

# Calendar range - March to April 2026
CAL_START = date(2026, 3, 15)
CAL_END = date(2026, 4, 15)
TODAY = date.today()

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def is_confirmed(entry):
    note = entry.get("note", "")
    return "Confirmed" in note or "confirmed" in note

def render_card(e):
    is_cov = e.get("is_coverage", False)
    if is_cov:
        style = 'border-left:4px solid #E65100;background:#FFFFFF;box-shadow:0 1px 3px rgba(0,0,0,0.08)'
    else:
        style = 'border-left:2px dashed #808285;background:#F9F9F9;box-shadow:none'

    ticker = e["ticker"]
    market = e.get("market", "hk")
    flag = '<span class="flag">\U0001f1e8\U0001f1f3</span> ' if market == "cn" else ""

    confirmed = is_confirmed(e)
    source_url = e.get("source_url", "")

    if confirmed and source_url:
        status = f'<a href="{source_url}" target="_blank" class="status confirmed" title="Click for source">&#10003;</a>'
    elif confirmed:
        status = '<span class="status confirmed">&#10003;</span>'
    else:
        status = '<span class="status estimated">Est.</span>'

    rating = e.get("rating", "")
    if rating == "Buy":
        badge = ' <span class="badge" style="background:#E65100">Buy</span>'
    elif rating == "Neutral":
        badge = ' <span class="badge" style="background:#232387">Neutral</span>'
    else:
        badge = ""

    time_str = e.get("time", "TBC")
    time_html = f' <span class="time">{time_str}</span>' if time_str and time_str != "TBC" else ""

    analyst = e.get("lead_analyst", "")
    analyst_html = f'<div class="analyst">{analyst}</div>' if analyst else ""

    return f'''<div class="card" style="{style}">
  <div class="card-head">{flag}<b>{ticker}</b>&nbsp;&nbsp;{e["company_cn"]}</div>
  <div class="card-en">{e["company_en"]}</div>
  <div class="card-meta">{status}{badge}{time_html}</div>
  {analyst_html}
</div>'''

def generate_html(data):
    # Filter out US stocks
    hk_cn = [e for e in data if e.get("market") in ("hk", "cn")]

    # Separate into confirmed (on grid) and TBC (bottom section)
    dated = {}
    tbc = []
    for e in hk_cn:
        d = e.get("date", "TBC")
        if d and d != "TBC" and is_confirmed(e):
            dated.setdefault(d, []).append(e)
        else:
            tbc.append(e)

    # Sort dated entries: coverage first within each date
    for d in dated:
        dated[d].sort(key=lambda x: (0 if x.get("is_coverage") else 1, x["ticker"]))

    # Sort TBC: coverage first, then by ticker
    tbc.sort(key=lambda x: (0 if x.get("is_coverage") else 1, x["ticker"]))

    # Count stats
    cov_count = sum(1 for e in hk_cn if e.get("is_coverage"))
    non_cov_count = len(hk_cn) - cov_count

    # Build calendar weeks (Mon-Fri only, 5 columns)
    from datetime import timedelta
    cal_start_monday = CAL_START - timedelta(days=CAL_START.weekday())

    weeks = []
    current = cal_start_monday
    while current <= CAL_END:
        week = []
        for i in range(5):  # Mon-Fri only
            day = current + timedelta(days=i)
            week.append(day)
        weeks.append(week)
        current += timedelta(days=7)

    # Render calendar rows
    rows_html = ""
    for week in weeks:
        rows_html += "<tr>"
        for day in week:
            is_out = day < CAL_START or day > CAL_END
            is_today = day == TODAY

            classes = ["day-cell"]
            if is_out:
                classes.append("out-of-range")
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

    # TBC section
    tbc_cards = "".join(render_card(e) for e in tbc)

    generated_date = TODAY.strftime("%Y-%m-%d")

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CMSI Automotive Earnings Calendar | March - April 2026</title>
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
  background: linear-gradient(135deg, #EF6C00, #E65100);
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
.legend {{
  display: flex;
  justify-content: center;
  gap: 24px;
  padding: 10px 20px;
  background: #FFF8F0;
  border-bottom: 1px solid #FFE0B2;
  flex-wrap: wrap;
}}
.legend-item {{
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #666;
}}
.legend-swatch {{
  width: 20px;
  height: 14px;
  border-radius: 2px;
}}
.badge {{
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  vertical-align: middle;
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
  background: #F57C00;
  color: #fff;
  font-weight: 600;
  font-size: 15px;
  padding: 10px 4px;
  text-align: center;
  border: 1px solid #E65100;
}}
table.calendar td {{
  border: 1px solid #FFE0B2;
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
.day-cell.today {{
  border: 2px solid #EF6C00;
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
.card-meta {{
  margin-top: 2px;
  display: flex;
  align-items: center;
  gap: 6px;
}}
.time {{
  font-size: 12px;
  color: #666;
}}
.analyst {{
  font-size: 12px;
  color: #999;
  margin-top: 2px;
}}
.flag {{
  font-size: 11px;
}}
.status {{
  font-size: 11px;
  padding: 1px 5px;
  border-radius: 3px;
  vertical-align: middle;
  margin-left: 2px;
}}
.status.confirmed {{
  color: #2E7D32;
  background: #E8F5E9;
  font-weight: 600;
}}
a.status.confirmed {{
  text-decoration: none;
  cursor: pointer;
}}
a.status.confirmed:hover {{
  background: #C8E6C9;
}}
.status.estimated {{
  color: #E65100;
  background: #FFF3E0;
  font-weight: 500;
}}
.tbc-section {{
  margin-top: 20px;
  padding: 16px;
  background: #FFF8F0;
  border: 1px solid #FFE0B2;
  border-radius: 6px;
}}
.tbc-section h3 {{
  font-size: 16px;
  color: #666;
  margin-bottom: 10px;
  font-weight: 500;
}}
.tbc-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 10px;
}}
.footer {{
  text-align: center;
  padding: 28px;
  color: #555;
  font-size: 16px;
  border-top: 2px solid #F57C00;
  margin-top: 20px;
}}
.footer .team-name {{
  font-size: 20px;
  color: #E65100;
  font-weight: 600;
  margin-bottom: 10px;
}}
.footer .analyst-line {{
  margin: 4px 0;
  font-size: 16px;
}}
.stats {{
  text-align: center;
  padding: 6px;
  font-size: 11px;
  color: #999;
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
  <h1>招商证券国际 &nbsp;|&nbsp; CMSI Automotive Team</h1>
  <h2>Earnings Calendar: March - April 2026</h2>
  <div class="subtitle">汽车行业业绩会日历 &nbsp;&bull;&nbsp; {cov_count} Coverage + {non_cov_count} Non-coverage Companies</div>
</div>

<div class="legend">
  <div class="legend-item">
    <div class="legend-swatch" style="border-left:4px solid #E65100;background:#fff;border:1px solid #ddd;border-left:4px solid #E65100;"></div>
    CMSI Coverage 覆盖
  </div>
  <div class="legend-item">
    <div class="legend-swatch" style="border-left:2px dashed #808285;background:#F9F9F9;border:1px dashed #aaa;"></div>
    Non-coverage 非覆盖
  </div>
  <div class="legend-item">
    <span class="badge" style="background:#E65100">Buy</span> 增持
  </div>
  <div class="legend-item">
    <span class="badge" style="background:#232387">Neutral</span> 中性
  </div>
  <div class="legend-item">
    <span class="status confirmed">&#10003;</span> Confirmed 已确认
  </div>
  <div class="legend-item">
    <span class="status estimated">Est.</span> Estimated 预估
  </div>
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

  <div class="tbc-section">
  <h3>日期待定 / Date TBC</h3>
  <div class="tbc-grid">{tbc_cards}</div>
</div>
</div>

<div class="footer">
  <div class="team-name">CMSI Automotive Team</div>
  <div class="analyst-line">梁勇活 Liang Yonghuo &nbsp;|&nbsp; +86 755 8290 4571 &nbsp;|&nbsp; liangy6@cmschina.com.cn</div>
  <div class="analyst-line">殷浩程 Harrison Yin &nbsp;|&nbsp; +86 755 8308 2215 &nbsp;|&nbsp; yinhc@cmschina.com.cn</div>
  <div style="margin-top:12px;font-size:13px;color:#aaa">
    Note: Dates are preliminary and subject to change. 日期为初步预估，以公司正式公告为准。<br>
    Generated: {generated_date} &nbsp;|&nbsp; Data source: HKEX, Company IR, Bloomberg
  </div>
</div>

</body>
</html>'''
    return html

def main():
    data = load_data()
    html = generate_html(data)
    with open(OUTPUT_HTML, "w") as f:
        f.write(html)
    print(f"Generated {OUTPUT_HTML}")
    print(f"  HK/CN companies: {sum(1 for e in data if e.get('market') in ('hk','cn'))}")
    print(f"  US companies (excluded): {sum(1 for e in data if e.get('market') == 'us')}")

if __name__ == "__main__":
    main()
