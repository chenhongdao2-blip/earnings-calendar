# VEEV Word 文档损坏修复报告

**日期**: 2026-03-14
**文件**: `generate_report.py`（唯一修改文件）
**问题**: `output_VEEV_fix8/earnings_VEEV_2026-03-13_CN.docx` Word 打不开

---

## 问题诊断

### 现象
fix8 生成的 .docx 在 Word 中报错 "Word experienced an error trying to open the file"，而 fix5 能正常打开。

### 排除项（均非元凶）
- ZIP 结构、Content_Types、styles、numbering、header/footer、namespace
- 图片引用（rId20-23 全部正确）
- 空 `w:t` 元素
- 财务报表单独也不是唯一原因

### 根因确认
**python-docx 内部状态与 lxml 直接操作混用**导致文档结构损坏。

fix8 比 fix5 多了 3 个操作，全部共享同一个反模式：
1. 用 python-docx API（`doc.add_paragraph()`, `add_picture()`）创建内容（append 到 body 末尾）
2. 用 raw lxml 的 `body.remove()` + `target.addprevious(elem)` 搬移到目标位置

python-docx 的 `add_picture()` 会维护 Part 关系引用和 element 缓存。直接用 lxml 移动这些元素后，python-docx 内部状态变成 stale，`doc.save()` 时写出损坏的 XML。

---

## 三个损坏向量

| # | 位置 | 函数 | 操作描述 |
|---|------|------|----------|
| V1 | 封面图表 | `_fill_cover_tables()` | raw `OxmlElement('w:p')` → `Paragraph()` wrap → `add_picture()` → `parent.insert()` |
| V2 | Body 内容搬移 | `_replace_body_section()` | `getnext()` 收集新元素 → `body.remove()` + `breaks[1].addprevious()` |
| V3 | 财务报表 | `_insert_financial_statements()` | 同 V2 的 remove + addprevious 模式 |

### 关键测试证据
| 测试 | 内容 | 结果 | 结论 |
|------|------|------|------|
| TestG | fix5 壳 + fix8 document.xml | 打不开 | 问题在 document.xml |
| TestI | 仅保留封面 21 个元素 | 打不开 | V1 独立就能导致损坏 |
| TestL | 去掉财务报表 | 打不开 | V2 也独立导致损坏 |

---

## 修复方案：Serialize-Reparse

### 核心思路
移动元素前，先序列化为 XML bytes → 从 body 删除原始元素 → 反序列化为全新 lxml 元素 → 插入目标位置。新元素与 python-docx 内部缓存完全解耦。

### 新增方法

```python
@staticmethod
def _safe_relocate_elements(body, elements, insert_before):
    """Relocate elements by serialize-reparse to break python-docx state coupling."""
    from lxml import etree
    for elem in elements:
        xml_bytes = etree.tostring(elem, with_tail=False)
        body.remove(elem)
        fresh = etree.fromstring(xml_bytes)
        insert_before.addprevious(fresh)
```

### V1 修复（封面图表插入）

**Before** (损坏):
```python
new_para = OxmlElement('w:p')        # raw lxml 创建
parent.insert(idx, new_para)          # raw insert
para_obj = Paragraph(new_para, doc)   # 包装为 python-docx 对象
run.add_picture(chart_path, ...)      # python-docx API → 创建内部 Part 引用
```

**After** (修复):
```python
# 1. 用 python-docx API 完整创建（内部状态一致）
chart_p = doc.add_paragraph()
chart_p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
chart_run = chart_p.add_run()
chart_run.add_picture(chart_path, width=Inches(2.31), height=Inches(1.6))

# 2. Serialize-reparse 切断内部状态耦合
chart_xml = etree.tostring(chart_p._element, with_tail=False)
body.remove(chart_p._element)
fresh_chart = etree.fromstring(chart_xml)
parent.insert(target_index, fresh_chart)
```

Source line（"资料来源：彭博"）同理处理。

### V2 修复（Body 内容搬移）

**Before**:
```python
for elem in new_elements:
    body.remove(elem)
    breaks[1].addprevious(elem)  # 直接移动 python-docx 管理的元素
```

**After**:
```python
self._safe_relocate_elements(body, new_elements, breaks[1])
```

### V3 修复（财务报表插入）

**Before**:
```python
body.remove(outer_tbl)
insert_before.addprevious(outer_tbl)
for elem in new_elements:
    body.remove(elem)
    insert_before.addprevious(elem)
```

**After**:
```python
# outer_tbl 是纯 raw XML（无 python-docx state），直接移动安全
if outer_tbl.getparent() is body:
    body.remove(outer_tbl)
insert_before.addprevious(outer_tbl)

# source_p 由 python-docx 创建，必须 safe relocate
self._safe_relocate_elements(body, new_elements, insert_before)
```

---

## 附加修复

### NoneType 防护
模板段落的 `para.text` 可能返回 `None`，导致 `"keyword" in para.text` 抛出 `TypeError`。在 5+ 个位置添加了 `para.text or ""` 防护。

### OOXML 合规性修复（已有，本次未改动）
- `_ensure_all_tc_have_p()`: 每个 `w:tc` 必须有直接 `w:p` 子节点
- `_ensure_all_shd_have_color()`: 每个 `w:shd` 必须有 `w:color='auto'`
- `_fix_docpr_id_collisions()`: `wp:docPr` ID 不能与 header/footer 中的冲突
- `_fix_empty_sdt_content()`: `w:sdtContent` 不能为空

---

## 使用的工具和 Agent

| 工具/Agent | 用途 |
|-----------|------|
| **Claude Opus 4.6**（主 agent） | 诊断根因、设计修复方案、编写代码 |
| **Read tool** | 读取 generate_report.py（3196 行）、分析现有代码结构 |
| **Edit tool** | 精确修改 generate_report.py 中的 3 个损坏向量 + NoneType 防护 |
| **Bash tool** | 运行 `generate_report.py` 重新生成报告、验证 ZIP/XML 完整性 |
| **EnterPlanMode** | 制定修复计划（`frolicking-jingling-gray.md`） |

### 未使用的 Agent（无需委派）
本次修复只涉及单个文件的精确代码修改，无需多文件协作或外部研究，因此全部由主 agent 直接完成，未委派给 orchestrator、coder、scout 等子 agent。

---

## 验证结果

```
[generate_report] Coverage data found: Veeva Systems
[generate_report] DCF data found: VEEV_DCF_Model.xlsx
[generate_report] Inserted relative performance chart on cover page   ← V1 ✓
[generate_report] OOXML safety: added direct w:p to 1 cell(s)
[generate_report] OOXML safety: reassigned 2 colliding docPr ID(s)
[generate_report] Filled cover summary: 3 highlights, 3 sections
[generate_report] Inserted financial forecast page (2-col layout)     ← V3 ✓
[generate_report] Saved: .../earnings_VEEV_2026-03-14_CN.docx
```

ZIP 完整性: 57 entries, document.xml 459KB, 23 relationships, 4 images 全部正确引用。
Word 打开: **成功**。
