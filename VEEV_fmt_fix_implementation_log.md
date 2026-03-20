# VEEV 财务报表格式修复 — 完整实现日志

**日期**: 2026-03-14
**修改文件**: `~/.claude/skills/earnings-house/scripts/generate_report.py`
**Git 范围**: `0e5b643..bdf50d7`（4 个 auto-commit）
**输出目录**: `~/earnings-output/output_VEEV_fmt_test/`
**参考格式**: 康诺亚 (2162 HK) 首次覆盖报告 p31 财务预测表

---

## 一、问题清单

| # | 问题 | 现象 | 根因 |
|---|------|------|------|
| 1 | CN 版中英文混排 | Cash Flow 16行 + Ratios 8行显示英文 | `dcf_data.json` 中 `label_cn` 为空，代码无 fallback |
| 2 | Subtotal 行未加粗 | 毛利、资产总额、经营利润等行无粗体 | 仅依赖 `dcf_data.json` 的 `bold` 字段，无自动检测 |
| 3 | Ratios 未分区 | 所有 ratio 行挤在一个"财务比率"表中 | 代码不区分增长率 vs 盈利能力指标 |
| 4 | 百分比格式错误 | Ratio 数值显示 0.72 而非 72.0% | 原始数据为小数，无格式转换 |

---

## 二、解决方案总览

**原则**：仅改 `generate_report.py`（展示层），不动 `extract_dcf.py`（数据层）

```
dcf_data.json (不动)
    ↓
generate_report.py (4处改动)
    ├─ 新增常量: FINANCIAL_LABEL_CN, BOLD_LABEL_PATTERNS, RATIO_GROWTH_LABELS
    ├─ 新增函数: _translate_financial_label(), _is_bold_financial_row(), _format_ratio_value()
    ├─ 改动1: 数据行循环 — CN 翻译 fallback + 粗体自动检测
    └─ 改动2: Ratios 区域 — 拆分两子表 + 百分比格式化
```

---

## 三、代码变更详解

### 3.1 新增常量（~L44-113）

#### `FINANCIAL_LABEL_CN` — 中文翻译字典（50+ 条）

```python
FINANCIAL_LABEL_CN = {
    # Cash Flow（16行，dcf_data.json 中 label_cn 全空）
    "profit/(loss) after tax": "税后利润",
    "profit after tax": "税后利润",
    "depreciation and amortization": "折旧及摊销",
    "stock-based compensation": "股份薪酬",
    "share-based compensation": "股份薪酬",
    "changes in working captial": "营运资金变动",   # 注意原数据拼写错误 captial
    "changes in working capital": "营运资金变动",
    "other cash flow before wc movements": "其他经营现金流",
    "net cash from operating activities": "经营活动净现金流",
    "purchases of properties and equipment": "购置固定资产",
    "other investing activity": "其他投资活动",
    "net cash used in investing activity": "投资活动净现金流",
    "net cash used in investing activities": "投资活动净现金流",
    "exercise of options": "行使期权",
    "other financing activity": "其他融资活动",
    "net cash from (used in) financing activities": "融资活动净现金流",
    "net cash from financing activities": "融资活动净现金流",
    "net change in cash and cash equivalent": "现金及等价物净变动",
    "cash and cash equivalent at beginning": "期初现金及等价物",
    "cash and cash equivalent at the end": "期末现金及等价物",
    "effect of foreign exchange rate changes": "汇率变动影响",
    "free cash flow": "自由现金流",
    "dividends": "股息",
    "dividend paid": "已付股息",
    "capex": "资本开支",

    # Ratios - Growth（3行）
    "turnover": "收入增长",
    "operating profit": "经营利润增长",
    "net profit (after mi)": "净利润增长",

    # Ratios - Profitability（7行）
    "gross margin": "毛利率",
    "operating margin": "经营利润率",
    "net margin (after mi)": "净利润率",
    "asset/equity": "资产/股东权益",
    "total liabilities/equity": "总负债/股东权益",
    "roe": "股本回报率",
    "roa": "资产回报率",

    # IS/BS fallbacks（通用覆盖）
    "revenue": "收入", "cost of sales": "销售成本",
    "gross profit": "毛利", "operating income": "经营利润",
    "net income": "净利润",
    "total current assets": "流动资产总额",
    "total assets": "资产总额",
    "total liabilities": "负债总额",
    "shareholders' equity": "所有者权益",
    # ... 等
}
```

**设计决策**：
- 字典 key 统一为 lowercase，匹配时 `label.strip().lower()`
- 同义词多条目覆盖（如 `stock-based` / `share-based`）
- 保留了原数据中的拼写错误（`captial`）作为匹配项
- fallback 函数还支持子串最长匹配，应对未知变体

#### `BOLD_LABEL_PATTERNS` — 粗体标记集合

```python
BOLD_LABEL_PATTERNS = {
    "gross profit", "operating income", "operating profit", "ebit",
    "profit before tax", "income before tax",
    "net income", "net profit", "net earnings",
    "net income available to the company",
    "total current assets", "total non-current assets", "total assets",
    "total current liabilities", "total non-current liabilities", "total liabilities",
    "shareholders' equity", "stockholders' equity", "total equity",
    "net cash from operating", "net cash used in investing",
    "net cash from (used in) financing", "net cash from financing",
    "net change in cash", "cash and cash equivalent at the end",
    "free cash flow",
}
```

**设计决策**：用 `any(pat in norm)` 子串匹配，而非精确匹配，更鲁棒。

#### `RATIO_GROWTH_LABELS` — 增长率 vs 盈利能力分组

```python
RATIO_GROWTH_LABELS = {"turnover", "operating profit", "net profit (after mi)"}
```

属于此集合的进"年成长率(%)"子表，其余进"盈利与营运能力(%)"子表。

---

### 3.2 新增辅助函数（~L117-142）

#### `_translate_financial_label(label)` — 翻译 fallback

```python
def _translate_financial_label(label):
    norm = label.strip().lower()
    # 1. 精确匹配
    if norm in FINANCIAL_LABEL_CN:
        return FINANCIAL_LABEL_CN[norm]
    # 2. 最长子串匹配（应对未知变体）
    best, best_cn = "", ""
    for key, cn in FINANCIAL_LABEL_CN.items():
        if key in norm and len(key) > len(best):
            best, best_cn = key, cn
    return best_cn
```

**调用逻辑**：仅当 `row["label_cn"]` 为空时才 fallback，不覆盖已有翻译。

#### `_is_bold_financial_row(label)` — 粗体检测

```python
def _is_bold_financial_row(label):
    norm = label.strip().lower()
    return any(pat in norm for pat in BOLD_LABEL_PATTERNS)
```

**调用逻辑**：与 `row["bold"]` 做 OR，即 DCF 标记 + 自动检测 两者取并集。

#### `_format_ratio_value(val_str)` — 百分比格式化

```python
def _format_ratio_value(val_str):
    if val_str in ("—", "", None):
        return val_str or "—"
    try:
        v = float(val_str)
        return f"{v * 100:.1f}%"
    except (ValueError, TypeError):
        return str(val_str)
```

**示例**：`"0.72"` → `"72.0%"`，`"—"` → `"—"`

---

### 3.3 修改数据行循环（~L1902-1919）

**改动位置**：`_build_nested_financial_table()` 方法内的 data rows 循环

**改前**：
```python
for row in rows_data:
    label = row.get("label", "")
    if lang == "cn" and row.get("label_cn"):
        label = row["label_cn"]
    vals = row.get("values", [])
    is_bold = row.get("bold", False)
```

**改后**：
```python
for row in rows_data:
    label = row.get("label", "")
    if lang == "cn":
        if row.get("label_cn"):
            label = row["label_cn"]
        else:
            cn = _translate_financial_label(label)
            if cn:
                label = cn
    vals = row.get("values", [])
    is_bold = row.get("bold", False) or _is_bold_financial_row(row.get("label", ""))
```

**影响**：
- 解决问题 #1（CN 翻译 fallback）
- 解决问题 #2（Subtotal 自动加粗）
- EN 版不受影响（`lang == "cn"` 条件保护）

---

### 3.4 修改 Ratios 区域（~L1762-1802）

**改动位置**：`_build_financial_forecast_page()` 方法内的 Ratios 区域

**改前**：所有 ratio_rows 放入单个"财务比率"表
```python
if cf and cf.get("rows") and len(cf["rows"]) > 16:
    ratio_rows = [r for r in cf["rows"][16:]
                  if r.get("label", "").strip().lower() != "check"]
    if ratio_rows:
        ratio_title = "财务比率" if lang == "cn" else "Financial Ratios"
        ratio_tbl = self._build_nested_financial_table(
            ratio_title, "", cf["headers"], ratio_rows,
            FINFORECAST_RIGHT_WIDTH, lang)
        right_tc.append(ratio_tbl)
```

**改后**：拆分为两个子表 + 百分比格式化
```python
if cf and cf.get("rows") and len(cf["rows"]) > 16:
    all_ratio_rows = [r for r in cf["rows"][16:]
                      if r.get("label", "").strip().lower() != "check"]

    # 百分比格式化（0.72 → "72.0%"）
    for r in all_ratio_rows:
        r["values"] = [_format_ratio_value(v) for v in r.get("values", [])]

    # 分组
    growth_rows = [r for r in all_ratio_rows
                   if r.get("label", "").strip().lower() in RATIO_GROWTH_LABELS]
    profit_rows = [r for r in all_ratio_rows
                   if r.get("label", "").strip().lower() not in RATIO_GROWTH_LABELS]

    # 子表1: 年成长率 (%)
    if growth_rows:
        g_title = "年成长率 (%)" if lang == "cn" else "Growth (%)"
        g_tbl = self._build_nested_financial_table(...)
        right_tc.append(g_tbl)

    # 子表间 spacer（60 twips）
    if growth_rows and profit_rows:
        # ... spacer paragraph ...
        right_tc.append(sp3)

    # 子表2: 盈利与营运能力 (%)
    if profit_rows:
        p_title = "盈利与营运能力 (%)" if lang == "cn" else "Profitability (%)"
        p_tbl = self._build_nested_financial_table(...)
        right_tc.append(p_tbl)
```

**影响**：
- 解决问题 #3（Ratios 拆分两个子区域）
- 解决问题 #4（百分比格式）
- EN 版自动适配（标题用英文）

---

## 四、同期修复的 OOXML 安全问题

在调试格式问题的过程中，还发现并修复了几个 Word OOXML 兼容性问题：

### 4.1 `_fix_docpr_id_collisions()` — docPr ID 冲突修复

**问题**：python-docx 的 `add_picture()` 分配 `wp:docPr` ID 时只扫描 `document.xml`，不看 header/footer。当封面图表和模板 header 中的图片 ID 冲突时，Word 报错。

**方案**：收集 header/footer 中的所有 docPr ID → 重新分配 body 中冲突的 ID。

### 4.2 `_safe_relocate_elements()` — 序列化-重解析元素移动

**问题**：python-docx 的 `add_paragraph()`/`add_picture()` 创建的元素有内部状态缓存。用 lxml 的 `body.remove()` + `addprevious()` 直接移动会留下 stale refs，导致 Word 打开时报 corruption。

**方案**：移动元素前先 `etree.tostring()` 序列化 → `body.remove()` 删除原元素 → `etree.fromstring()` 解析出全新元素 → `addprevious()` 插入。完全断开与 python-docx 内部状态的耦合。

### 4.3 `_fix_empty_sdt_content()` — 空 SDT 内容修复

**问题**：清除 placeholder 内容后如果没写回任何内容，`w:sdtContent` 为空，Word 报错。

**方案**：在 `doc.save()` 前扫描所有 `w:sdtContent`，为空的补一个带正确 spacing 的 `w:p`。

### 4.4 封面图表插入改用 serialize-reparse 模式

**问题**：封面区域的图表插入用的是 raw XML + `Paragraph()` wrapping 混合模式，导致 docx 损坏。

**方案**：改为 python-docx API 创建 → serialize-reparse → 移动到目标位置。

### 4.5 `para.text` NoneType 防护

多处 `para.text` 可能返回 `None`（空段落），加了 `or ""` 防护避免 `in` 操作报错。

---

## 五、验证结果

| 检查项 | 结果 |
|--------|------|
| CN 报告生成 | ✅ `output_VEEV_fmt_test/earnings_VEEV_2026-03-14_CN.docx` |
| EN 报告生成 | ✅ `output_VEEV_fmt_test/earnings_VEEV_2026-03-14_EN.docx` |
| Word 正常打开 | ✅ 无回退/损坏 |
| Cash Flow 中文标签 | ✅ 16 行全部中文 |
| Ratios 中文标签 | ✅ 8 行全部中文 |
| Subtotal 加粗 | ✅ 毛利/资产总额/经营利润等 |
| Ratios 分两子区域 | ✅ "年成长率(%)" + "盈利与营运能力(%)" |
| 百分比格式 | ✅ 72.0% 而非 0.72 |
| EN 版不受影响 | ✅ |
| OOXML 安全检查 | ✅ shd/color, tc/p, docPr, sdtContent 全通过 |
| INVARIANTS.md 合规 | ✅ 所有规则验证完整 |

---

## 六、约束遵守

- ✅ **不修改 `extract_dcf.py`**（数据提取层纯净）
- ✅ **不破坏 serialize-reparse 模式**（fix10 修复完好）
- ✅ **不触碰 XML 核心函数**（`_build_forecast_data_row` 等未改）
- ✅ **INVARIANTS.md 全项检查通过**
- ✅ **git 版本控制**（4 个 auto-commit，可精确回滚）

---

## 七、回滚指南

```bash
# 查看改动历史
git -C ~/.claude/skills log --oneline -5 -- earnings-house/scripts/generate_report.py

# 回滚到修复前的版本
git -C ~/.claude/skills checkout 0e5b643 -- earnings-house/scripts/generate_report.py

# 或回滚单个 commit
git -C ~/.claude/skills revert <commit-hash>
```

**回滚前版本**: `0e5b643` (2026-03-13 15:11)
**修复后版本**: `bdf50d7` (2026-03-14 12:38)
