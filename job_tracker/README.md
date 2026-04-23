# BOSS 岗位半自动筛选 + Excel 追踪表生成器

> 定位：个人低频半自动整理工具。你手动查看岗位，脚本只负责解析、评分、汇总到 Excel，方便每日投递决策。

---

## 1. 项目设计说明

### 1.1 目标
- 不做高频爬虫，不绕过平台限制。
- 支持两种输入：
  - **方式A（推荐）**：你复制岗位文本到 `txt/md/html/json`，脚本解析。
  - **方式B**：你手动打开 BOSS 页面后，脚本通过 Playwright 读取**当前可见页面**岗位卡片。
- 结果写入 Excel `boss_job_tracker.xlsx`，并支持增量更新与状态追踪。

### 1.2 核心能力
- 基础过滤（学历、经验、地点、黑名单关键词）。
- AI相关度评分（0-100）。
- 个人匹配度评分（0-100）。
- 自动结论：建议投递 / 可备选 / 不建议。
- 按“岗位标题+公司名称+岗位链接”去重。
- 保留你手动填写列（是否已投、投递日期、沟通状态、面试状态、备注）。
- 输出多工作表：全部岗位 / 高匹配岗位 / 可备选岗位 / 已投递岗位。

### 1.3 评分规则（可维护）
规则在 `scorer.py` 中集中实现：
- 学历低于大专：排除。
- 经验 >3年：降权。
- 命中销售/客服/行政关键词：排除。
- AI/技术关键词命中越多分越高。
- 贵阳与主城区（南明/云岩/观山湖）加分。
- Python、自动化、实施、系统集成、数据处理加分。
- 高门槛（高学历/高年限）扣分。

---

## 2. 目录结构

```text
job_tracker/
  main.py
  config.yaml
  parser.py
  scorer.py
  excel_writer.py
  models.py
  utils.py
  requirements.txt
  README.md
  output/
```

---

## 3. 安装步骤（Windows 友好）

### 3.1 创建虚拟环境并安装依赖
```bash
cd job_tracker
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3.2 若使用 Playwright 模式，安装浏览器内核
```bash
python -m playwright install chromium
```

---

## 4. 如何登录/手动打开 BOSS 页面

仅在 `playwright` 模式需要：
1. 运行脚本后会自动打开浏览器。
2. 你手动登录 BOSS 并打开岗位搜索结果页。
3. 回到终端按回车，脚本读取当前页面可见岗位。

> 注意：脚本只读取你当前页面可见内容，不做全站抓取。

---

## 5. 如何运行脚本

### 5.1 方式A：解析本地文本文件（推荐）
```bash
python main.py --mode file --input "D:\\data\\boss_jobs_today.md"
```

支持输入格式：`.txt` `.md` `.html` `.json`

### 5.2 方式B：读取当前手动打开网页
```bash
python main.py --mode playwright
```

可选无头模式（一般不建议）：
```bash
python main.py --mode playwright --headless
```

### 5.3 指定输出文件（默认已设置）
```bash
python main.py --mode file --input "jobs.txt" --output "output/boss_job_tracker.xlsx"
```

---

## 6. Excel 输出位置

默认输出到：

```text
job_tracker/output/boss_job_tracker.xlsx
```

工作表包括：
- 全部岗位
- 高匹配岗位
- 可备选岗位
- 已投递岗位

---

## 7. 如何修改筛选条件

编辑 `config.yaml`：
- `include_keywords`：希望优先命中的 AI/技术关键词。
- `exclude_keywords`：希望排除的岗位关键词。
- `city_keywords`：城市范围关键词。
- `district_keywords`：重点区县/商圈关键词。
- `title_blacklist`：岗位标题黑名单。

你可以每周根据投递反馈微调一次关键词和权重。

---

## 8. 手动状态追踪建议

在 Excel 的以下列手工填写：
- 是否已投
- 投递日期
- 沟通状态
- 面试状态
- 备注

下次脚本更新时，这些列会自动保留，不会被覆盖。

---

## 9. 常见问题

1) **为什么某些字段为空？**
- 因为来源文本可能缺失对应信息，建议复制更完整的岗位详情。

2) **为何有的岗位被判定“不建议”？**
- 通常是命中排除词、经验门槛高、地点偏离通勤圈、AI相关度低。

3) **如何提高推荐准确度？**
- 在 `config.yaml` 补充你常见目标关键词；将不感兴趣岗位词加入黑名单。
