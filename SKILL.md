---
name: chictr-search_diy
description: >
  调查中国临床试验注册中心（ChiCTR, chictr.org.cn）上的临床研究项目。支持按注册号精确检索、浏览最新注册、查看历史版本、提取项目关键信息（注册题目、研究类型、申办单位等），并核查论文/报告中引用注册号的真实性。
  触发词：ChiCTR检索、中国临床试验注册、查注册号、ChiCTR26、临床试验核查、chictr、临床试验注册信息
version: 1.1.0
base_dir: C:\Users\G1381\.workbuddy\skills\chictr-search_diy
agent_created: true
---

# chictr-search_diy — ChiCTR 中国临床试验注册中心调查

## 背景（2026-08 实测）

ChiCTR 是 WHO ICTRP 一级注册机构。当前网站（ASP.NET 4.0 后端 + 阿里云 WAF 防护）对**本机直连**（curl / Python requests / playwright headless）均拦截：

| 通道 | searchproj.html | showprojEN.html | showproj.html | hvshowproject.html | API /bin/chictr/api/* |
|------|-----------------|-----------------|---------------|--------------------|----------------------|
| WebFetch（主通道） | ✅ 200 | ✅ 200 完整字段 | ❌ 405 | ⚠️ 仅头部字段 | ⚠️ 返回"非法访问" |
| curl / Python | ❌ 405 | ❌ 405 | ❌ 405 | ❌ 405 | ⚠️ 空/非法访问 |
| playwright headless | ❌ 阻断页 | ❌ 阻断页 | ❌ 阻断页 | ❌ 阻断页 | - |

**核心结论：一律用 WebFetch 访问，不要用 curl/Python/playwright 直连。**

## 关键 URL 结构

| 用途 | URL | 说明 |
|------|-----|------|
| 按注册号检索 | `https://www.chictr.org.cn/searchproj.html?regno=ChiCTR2600130093` | **最可靠的检索参数**（GET），精确匹配；旧格式 `ChiCTR-ONRC-12002929` 同样有效 |
| 按疾病代码检索 | `https://www.chictr.org.cn/searchproj.html?studyailmentcode=8B11.1` | 有效但**覆盖不全**（多数项目疾病代码填写不规范） |
| 按试验主办单位检索 | `https://www.chictr.org.cn/searchproj.html?secsponsor=北京协和医院&country=北京&createyear=` | 有效（实测可用） |
| 按省份检索 | `https://www.chictr.org.cn/searchproj.html?country=北京&createyear=` 或 `?province=湖北` | 有效；**注意 `country` 参数填省份值（北京/湖北），填"中国"会 405** |
| 英文检索页 | `https://www.chictr.org.cn/searchprojEN.html?studyailmentcode=8B11.1&country=&createyear=&province=` | **同参数均可用**，返回英文结果（含注册号、英文题目） |
| 最新注册列表 | `https://www.chictr.org.cn/searchproj.html` | 默认显示最新注册（按注册时间倒序） |
| 分页 | `https://www.chictr.org.cn/searchproj.html?page=2` | 每页约 10 条 |
| 历史版本列表 | `https://www.chictr.org.cn/historyversionpub.html?regno=ChiCTR2600130093` | 列出各版本及 hvshowproject 链接 |
| 英文历史版本列表 | `https://www.chictr.org.cn/historyversionpubEN.html?regno=ChiCTR2600119088` | 英文版，返回版本号+创建时间+英文详情链接 |
| 历史版本详情 | `https://www.chictr.org.cn/hvshowproject.html?id=307972&v=1.0` | 需从版本列表页提取 id 与 v 参数；**仅能取到注册号/日期等头部字段**（正文 JS 渲染） |
| **英文详情页（推荐）** | `https://www.chictr.org.cn/showprojEN.html?proj=333868` | **完整字段可访问**（中英文题目、研究疾病、阶段、伦理、样本量与分组、纳入/排除标准、结局指标、随机盲法全部可取），新老项目均验证可用（含 2012-2014 年旧注册），proj 为列表页链接中的数字 ID |
| 英文历史版本详情 | `https://www.chictr.org.cn/hvshowprojectEN.html?id=295513&v=1.0` | 英文版历史详情，**正文完整**（干预方案、样本量、结局指标、研究时间均可取） |
| 当前版中文详情 | `https://www.chictr.org.cn/showproj.html?proj=333868` | proj 为数字 ID；WebFetch 返回 405，不可用 |

## 执行流程

### 1. 按注册号查项目（最常见需求）

```text
WebFetch https://www.chictr.org.cn/searchproj.html?regno=ChiCTR2000030480
提示词：列出页面所有项目的注册号、注册题目、研究类型、注册时间、申办单位（表格形式）
```

返回的列表页包含：注册号、注册题目（含机构名）、研究类型、注册时间，以及历史版本链接和详情链接。

### 2. 按主题调查（无注册号时）

ChiCTR 的 GET 检索参数（2026-08 实测）：`regno`（注册号）✅、`studyailmentcode`（疾病代码）✅ 但覆盖不全、`secsponsor`（试验主办单位）✅、`country`/`province` ✅（**country 需填省份值如"北京"，填"中国"会 405**）；`keyword`/`diseasecode`/`disease` ❌ 被忽略（检索实际是 POST 表单）。英文检索页 `searchprojEN.html` 支持同样参数。
替代方案（按优先级）：
1. **通用搜索定位注册号**：Google/Bing 搜 `site:chictr.org.cn 主题词` 或 `ChiCTR 主题词 注册号`，拿到候选注册号后逐个用 `?regno=` 精确验证（**推荐，本技能主要工作流**）
2. **第三方镜像交叉验证**：pharnexcloud.com、medresman.org.cn 等收录 ChiCTR 项目，可补充候选注册号（注意：第三方数据可能有误，必须回 ChiCTR 官网 `?regno=` 验证）
3. **列表页翻页**：`?page=N` 逐页浏览最新注册（适合近期项目）
4. **ICTRP 交叉查**：WHO ICTRP（trialsearch.who.int）收录 ChiCTR 全部注册，可按疾病/干预检索后回 ChiCTR 核对

### 3. 查项目完整详情（推荐英文详情页）

```text
1. 从列表页结果中提取数字 ID：showproj.html?proj=<ID>
2. WebFetch https://www.chictr.org.cn/showprojEN.html?proj=<ID>
   提示词：列出注册号、中英文注册题目、研究疾病、研究类型、研究阶段、研究设计、盲法、伦理委员会、样本量与分组、主要/次要结局指标、纳入排除标准、随机方法、研究时间、申办单位
```

### 4. 核查注册号真实性（用于论文/伦理审查）

```text
1. WebFetch searchproj.html?regno=<待核查注册号>
   → 页面显示"共检索到 0 个符合检索条件的试验。/ 没有查询到任何符合条件的公开项目。"即注册号不存在
   → 若查到，对比：注册题目与论文题目是否一致、注册时间是否早于论文投稿、主要结局指标是否与论文一致
2. 查看历史版本 historyversionpub.html?regno=<注册号> → 检查是否有方案修改记录（注册后改方案是学术不端预警信号）
3. 若需完整字段（结局指标、样本量、纳入标准），用 showprojEN.html?proj=<数字ID> 获取
```

### 5. 查看历史版本

```text
WebFetch https://www.chictr.org.cn/historyversionpub.html?regno=ChiCTR2600130093
→ 得到版本列表（版本号、版本创建时间、hvshowproject 链接）
```

## 输出格式（结论前置、表格优先）

```markdown
## ChiCTR 项目信息：ChiCTRxxxxxx

| 字段 | 内容 |
|------|------|
| 注册号 | ChiCTRxxxxxx |
| 注册题目 | ...（含机构） |
| 研究类型 | 干预性研究/观察性研究/诊断试验 |
| 注册时间 | YYYY/MM/DD |
| 申办单位 | ... |

### 核查结论
- 注册号是否存在：✅/❌
- 与论文一致性：...
```

## 注意事项

- **WAF 策略可能变化**：若 WebFetch 也失败，先访问首页 `https://www.chictr.org.cn/` 确认站点可达；若首页 200 而检索页 405，则为路径级拦截，改用上述替代检索方案
- **编码**：页面为 UTF-8；WebFetch 已自动处理，无需额外解码
- **详情页**：中文 `showproj.html`/`hvshowproject.html` 均受限，**一律用英文 `showprojEN.html`/`hvshowprojectEN.html` 取完整字段**
- **第三方数据核实**：pharnexcloud 等平台整理的注册号可能出错（实测 ChiCTR2000035059 官网查无），务必回 ChiCTR 官网验证
- **检索覆盖盲区**：ChiCTR 疾病代码填写不规范（约 98% 项目无有效代码），按 `studyailmentcode` 检索会严重漏项；主题检索应以"通用搜索 → 注册号逐个验证"为主
- **区分注册平台**：`CTRxxxx` 编号属于国家药监局药物临床试验登记平台（chinadrugtrials.org.cn），不是 ChiCTR 注册号
- **数据时效**：列表页即最新数据（含当天注册），无需缓存

## 不适用场景

- 需要 ChiCTR 注册系统内部数据（需登录账号，本站仅公开检索）
- 临床试验**结果数据**（ChiCTR 公开库不含结果表，结果需查论文或 ICTRP）

## 变更记录

- **v1.1.0（2026-08-14）**：loop 验证后更新——新增英文通道 `searchprojEN.html`/`historyversionpubEN.html`（实测可用）；确认 `showprojEN.html` 对新老项目（2012-2026）均返回完整字段；确认 `hvshowprojectEN.html` 正文完整；修正 `country` 参数说明（须填省份值，填"中国"返回 405）；补充无效注册号返回形态（"共检索到 0 个"）；确认 `province` 参数可用
- **v1.0.0（2026-08-14）**：初版，基于首轮实测（WAF 通道矩阵、regno 检索、showprojEN 详情）
