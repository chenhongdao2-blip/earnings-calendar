# NDR Calendar 使用说明

## 文件结构

```
~/earnings-output/ndr/
├── ndr_calendar_data.json      # 数据源（手动编辑）
├── ndr_calendar.py              # 生成脚本
├── ndr_calendar_2026_03.html    # 生成的日历 HTML
├── ndr_calendar_2026_03.png     # 截图输出
└── index.html                   # HTML 复制品（供 Chrome headless 使用）
```

## 快速更新

### 方法 1：一键更新（推荐）

```bash
cd ~/earnings-output/ndr && \
python3 ndr_calendar.py && \
cp ndr_calendar_2026_03.html index.html && \
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu \
  --screenshot=ndr_calendar_2026_03.png \
  --window-size=1400,2400 \
  "file://$(pwd)/index.html" 2>/dev/null && \
echo "✓ Done - HTML + PNG updated"
```

### 方法 2：分步执行

```bash
# 1. 编辑数据
vim ~/earnings-output/ndr/ndr_calendar_data.json

# 2. 生成 HTML
cd ~/earnings-output/ndr && python3 ndr_calendar.py

# 3. 生成 PNG
cp ndr_calendar_2026_03.html index.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu \
  --screenshot=ndr_calendar_2026_03.png \
  --window-size=1400,2400 \
  "file://$(pwd)/index.html"
```

## 数据格式

### 跨天事件（推荐）

```json
{
  "ticker": "1024 HK",
  "company_cn": "快手",
  "company_en": "Kuaishou",
  "market": "hk",
  "date_range": {
    "start": "2026-03-27",
    "end": "2026-03-31"
  },
  "contact_role": "IRD"
}
```

### 单日事件（支持但不推荐）

```json
{
  "ticker": "BILI US",
  "company_cn": "哔哩哔哩",
  "company_en": "Bilibili",
  "market": "us",
  "date": "2026-03-19",
  "contact_role": "IR"
}
```

## 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `ticker` | string | ✓ | 股票代码（如 "667 HK", "BILI US"） |
| `company_cn` | string | ✓ | 中文公司名 |
| `company_en` | string | ✓ | 英文公司名 |
| `market` | string | ✓ | 市场代码："hk" / "cn" / "us" |
| `date_range` | object | ✓* | 跨天事件的起止日期 |
| `date_range.start` | string | ✓* | 开始日期（YYYY-MM-DD） |
| `date_range.end` | string | ✓* | 结束日期（YYYY-MM-DD） |
| `contact_role` | string |  | 联系人角色："IRD" / "IR" / "CFO/IR" 等 |

\* `date_range` 和 `date` 二选一（推荐使用 `date_range`）

## 市场标识映射

- `"hk"` → 🇭🇰 (港股)
- `"cn"` → 🇨🇳 (A股)
- `"us"` → 🇺🇸 (美股)

## 联系人角色标签样式

- **IRD** (Investor Relations Director) - 蓝色标签
- **IR** (Investor Relations) - 蓝色标签
- **CFO/IR** (CFO + IR) - 蓝色标签

所有角色标签统一样式：浅蓝背景 (#E3F2FD)，深蓝文字 (#1565C0)

## 设计特点

### 1. 跨天展开
- 19-21日的事件会在 19、20、21 三天都显示完整卡片
- 每天的卡片内容完全相同
- 便于快速查看某天有哪些 NDR 活动

### 2. 统一样式
- 所有公司卡片使用相同的蓝色边框 (#2196F3)
- 无覆盖股/非覆盖股区分
- 无评级 badge

### 3. 排序规则
- 每天的卡片按 ticker 字母序排列
- 简单清晰，无优先级逻辑

## 常见操作

### 添加新的 NDR

```bash
# 1. 编辑 JSON 文件
vim ~/earnings-output/ndr/ndr_calendar_data.json

# 2. 添加新条目
{
  "ticker": "NEW US",
  "company_cn": "新公司",
  "company_en": "New Company",
  "market": "us",
  "date_range": {
    "start": "2026-03-25",
    "end": "2026-03-27"
  },
  "contact_role": "IR"
}

# 3. 重新生成
cd ~/earnings-output/ndr && python3 ndr_calendar.py
```

### 修改现有 NDR 日期

```bash
# 直接编辑 JSON，修改 date_range.start 和 date_range.end
vim ~/earnings-output/ndr/ndr_calendar_data.json

# 重新生成
cd ~/earnings-output/ndr && python3 ndr_calendar.py
```

### 删除某个 NDR

```bash
# 从 JSON 数组中删除对应条目
vim ~/earnings-output/ndr/ndr_calendar_data.json

# 重新生成
cd ~/earnings-output/ndr && python3 ndr_calendar.py
```

## 输出说明

- **HTML 文件**: `ndr_calendar_2026_03.html`
  - 可在浏览器中打开查看
  - 支持打印（A3 横向）
  - 响应式设计

- **PNG 截图**: `ndr_calendar_2026_03.png`
  - 尺寸：1400x2400
  - 用于分享和演示
  - 高清截图

## 团队信息

底部显示 CMSI 互联网组团队信息：
- 王腾杰 +852 3189 6634 tommywong@cmschina.com.hk
- 李怡珊 CFA +852 3189 6122 crystalli@cmschina.com.hk
- 张贺楠 +852 3189 6751 henan.zhang@cmschina.com.hk

如需修改，编辑 `ndr_calendar.py` 第 368-384 行。

## 未来扩展

### 支持多月份

修改 `ndr_calendar.py` 中的常量：

```python
CAL_START = date(2026, 4, 1)  # 改为 4 月
CAL_END = date(2026, 4, 30)
OUTPUT_HTML = SCRIPT_DIR / "ndr_calendar_2026_04.html"  # 修改文件名
```

### 跨月事件

当前实现仅支持单月内事件。如需跨月支持（如 3月31日-4月2日），需要：
1. 生成两个月的日历
2. 在两个 HTML 中都包含该事件

## 故障排查

### 问题：PNG 生成失败

```bash
# 检查 Chrome 路径
ls -l "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 手动测试
open ~/earnings-output/ndr/ndr_calendar_2026_03.html
```

### 问题：卡片不显示

```bash
# 检查 JSON 格式
cd ~/earnings-output/ndr && python3 -m json.tool ndr_calendar_data.json

# 检查日期格式（必须是 YYYY-MM-DD）
grep "date_range" ndr_calendar_data.json
```

### 问题：跨天展开不正确

```bash
# 验证展开逻辑
cd ~/earnings-output/ndr && python3 -c "
import json
from ndr_calendar import expand_date_ranges
with open('ndr_calendar_data.json') as f:
    data = json.load(f)
expanded = expand_date_ranges(data)
print(f'Original: {len(data)} events')
print(f'Expanded: {len(expanded)} event days')
"
```

## 版本历史

- **v1.0** (2026-03-17) - 初始版本
  - 基于 earnings_calendar.py 架构
  - 支持跨天事件展开
  - 统一卡片样式
  - 联系人角色标签
