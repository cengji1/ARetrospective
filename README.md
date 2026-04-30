# 短线社 A 股复盘分析系统

一个面向 A 股短线复盘场景的全栈分析系统，覆盖市场情绪、涨停梯队、题材归因、龙虎榜、集合竞价、个人复盘和后台数据同步。项目采用 React + Vite + FastAPI + SQLite 架构，默认可用 mock 数据启动，真实数据源和 AI/搜索能力由使用者自行配置。

> 本项目仅用于学习、研究和复盘工具建设，不构成任何投资建议。

![Home dashboard](docs/images/home.png)

## 功能亮点

- **市场情绪看板**：聚合指数、涨跌分布、连板梯队、主线题材和机构动向。
- **涨停复盘**：支持涨停/炸板列表、连板天梯、概念分布、封板时段和个股详情。
- **题材归因**：按题材、事件、概念和个股维度组织复盘线索。
- **龙虎榜分析**：展示上榜个股、席位买卖、资金结构和历史回测。
- **集合竞价观察**：沉淀盘前竞价候选、强度信号和后续表现。
- **个人复盘**：维护观察计划、交易日志、复盘清单和自选池。
- **后台同步**：提供数据同步、缓存状态、NewsNow 配置和系统诊断接口。

## 系统截图

以下截图来自本地开发环境中的历史样本数据，用于展示公开市场复盘页面效果；未包含个人复盘记录、管理后台配置、API Key、Cookie 或浏览器登录态。

| 市场情绪 | 涨停复盘 |
| --- | --- |
| ![市场情绪](docs/images/home.png) | ![涨停复盘](docs/images/review.png) |

| 龙虎榜 | 题材分析 |
| --- | --- |
| ![龙虎榜](docs/images/dragon.png) | ![题材分析](docs/images/analysis.png) |

| 集合竞价 | 外围风向 |
| --- | --- |
| ![集合竞价](docs/images/auction.png) | ![外围风向](docs/images/external.png) |

更多截图见 [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md)。

## 技术栈

- 前端：React 18、Vite、TypeScript、Tailwind CSS、ECharts
- 后端：FastAPI、SQLModel、SQLite、Uvicorn
- 数据脚本：Python、AkShare、HTTPX、Playwright
- 可选增强：NewsNow、Tavily、LongCat、登录态采集器

## 系统架构

```mermaid
flowchart LR
  User["用户 / 复盘研究"] --> Web["React + Vite 前端"]
  Web --> API["FastAPI 后端 API"]
  API --> DB[("SQLite 本地数据库")]
  API --> Cache["图表 / 新闻 / 题材缓存"]
  Jobs["同步脚本 / 定时任务"] --> API
  Jobs --> Sources["公开行情 / 新闻 / 第三方数据源"]
  API --> AI["可选：Tavily / LongCat"]
```

## 数据同步流程

```mermaid
sequenceDiagram
  participant Admin as 管理端
  participant API as FastAPI
  participant Sync as 同步服务
  participant Source as 数据源
  participant DB as SQLite
  participant UI as 前端页面

  Admin->>API: 触发单日/批量同步
  API->>Sync: 创建同步任务
  Sync->>Source: 拉取行情、新闻、题材和龙虎榜数据
  Source-->>Sync: 返回结构化或原始数据
  Sync->>DB: 清洗、归一化、写入缓存和业务表
  UI->>API: 请求复盘页面数据
  API->>DB: 查询目标日期快照
  API-->>UI: 返回可视化数据
```

## 快速开始

### 1. 安装前端依赖

```bash
npm install
```

### 2. 安装后端依赖

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

如果需要使用依赖 Playwright 的采集脚本，再安装浏览器运行时：

```bash
python -m playwright install
```

### 3. 配置后端环境变量

```bash
copy .env.example .env
```

至少修改：

```env
ADMIN_TOKEN=change_me_in_production
```

常用可选配置：

- `TAVILY_API_KEY`：用于外围风向和搜索证据。
- `LONGCAT_API_KEY`：用于 AI 分析报告。
- `DABANKE_COOKIE_HEADER`、`JIUYAN_ACTION_COOKIE_HEADER`、`JIUYAN_ACTION_STORAGE_STATE_PATH`、`JIUYAN_ACTION_API_SIGNING_SECRET`：用于需要登录态或签名参数的数据源采集。

仓库不会提供任何真实 API Key、Cookie、数据库或个人复盘数据。

### 4. 初始化数据库和示例数据

在 `backend` 目录执行：

```bash
python scripts/init_db.py
python scripts/import_mock.py
```

这会生成本地 SQLite 数据库。数据库文件位于 `backend/data/`，不会提交到 Git。

### 5. 启动后端

```bash
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload
```

启动后可访问：

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/health

### 6. 启动前端

另开终端，在项目根目录执行：

```bash
npm run dev
```

默认访问：http://localhost:5173

Windows 下也可以执行：

```bash
start.cmd
```

该脚本要求已经安装前端依赖，并已创建 `backend/venv`。

## 测试与验证

```bash
npm run typecheck
npm run build
```

后端测试：

```bash
cd backend
venv\Scripts\activate
cd ..
npm run test:backend
```

部分后端测试依赖历史样本数据库。开源仓库默认不包含真实数据库，因此这些测试需要先初始化或导入对应样本数据后再运行。

## 数据源与缓存

详细数据源说明见 [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)。

原始开发目录中的 `backend/data/charts/` 是运行时生成的历史图表缓存，不属于核心源码，默认不提交到开源仓库。如果本地已经有图表文件，可放到：

```text
backend/data/charts/YYYY-MM-DD/
```

然后执行：

```bash
cd backend
python scripts/backfill_chart_snapshot_index.py
```

脚本会把磁盘上的图表文件回填到数据库索引中。

## Third-party Notices

本项目可以配置 NewsNow 热点源。如果需要本地 MCP 服务，建议使用官方包：

```bash
npx -y newsnow-mcp-server
```

来源和许可证见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## Security

真实 API keys、cookies、浏览器 storage state、SQLite 数据库和运行日志应保存在本地环境文件或本地数据目录中。安全策略和密钥处理说明见 [SECURITY.md](SECURITY.md)。

## Disclaimer

本项目展示的数据、分析结果和自动生成内容仅用于学习研究与软件工程实践，不构成投资建议。市场数据可能存在延迟、缺失或错误，使用者应自行校验数据来源，并自行承担投资决策风险。

## License

MIT License. See [LICENSE](LICENSE).
