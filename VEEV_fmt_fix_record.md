# VEEV 财务报表格式修复记录

**日期**: 2026-03-14
**修改文件**: `~/.claude/skills/earnings-house/scripts/generate_report.py`
**输出目录**: `~/earnings-output/output_VEEV_fmt_test/`

## 修复的 4 个问题

### 1. 中英文混排 → 纯中文标签
- **问题**: Cash Flow 16行 + Ratios 8行的 `label_cn` 在 dcf_data.json 中为空，CN版显示英文
- **方案**: 添加 `FINANCIAL_LABEL_CN` 翻译字典 + `_translate_financial_label()` fallback 函数
- **位置**: generate_report.py ~L44-125 (常量+函数), ~L1903-1911 (数据行循环)

### 2. Subtotal 行加粗
- **问题**: 毛利、资产总额、经营利润等 subtotal 行未加粗
- **方案**: 添加 `BOLD_LABEL_PATTERNS` 集合 + `_is_bold_financial_row()` 检测函数
- **位置**: generate_report.py ~L98-110 (常量), ~L128-131 (函数), ~L1913 (数据行循环)

### 3. Ratios 拆分两个子区域
- **问题**: 所有 ratio 行放在单个"财务比率"表中
- **方案**: 按 `RATIO_GROWTH_LABELS` 拆分为"年成长率(%)"和"盈利与营运能力(%)"两个子表
- **位置**: generate_report.py ~L113 (常量), ~L1762-1802 (`_build_financial_forecast_page`)

### 4. 百分比格式
- **问题**: Ratio 数值显示为小数（0.72）而非百分比（72.0%）
- **方案**: 添加 `_format_ratio_value()` 转换函数，在构建 ratio 子表前统一转换
- **位置**: generate_report.py ~L134-142 (函数), ~L1768-1769 (调用处)

## 参考格式
- 康诺亚 (2162 HK) 首次覆盖报告 p31 财务预测表

## 验证结果
- CN 报告: `output_VEEV_fmt_test/earnings_VEEV_2026-03-14_CN.docx` ✅ 生成成功
- EN 报告: `output_VEEV_fmt_test/earnings_VEEV_2026-03-14_EN.docx` ✅ 生成成功
- OOXML 安全检查全部通过，无回退 bug
- EN 版本不受影响

## 关键约束
- 未修改 `extract_dcf.py`（数据提取层保持纯净）
- 未破坏 fix10 的 serialize-reparse 模式
- 所有 INVARIANTS.md 规则已验证完整
