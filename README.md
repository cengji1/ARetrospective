# A股金融分析系统

一个基于 React、Vite、Tailwind CSS 和 FastAPI 的 A 股复盘分析系统，包含涨停复盘、龙虎榜、题材分析、情绪指标、个人复盘和后台同步能力。

## 功能概览

- 前端：React 18、Vite、Tailwind CSS、ECharts。
- 后端：FastAPI、SQLModel、SQLite。
- 数据：支持本地 mock 数据初始化，也支持配置第三方数据源后同步真实市场数据。
- 管理：受保护接口通过 `ADMIN_TOKEN` 鉴权。

## 目录结构

```text
.
├─ src/                 # 前端源码
├─ backend/
│  ├─ app/              # FastAPI 应用
│  ├─ scripts/          # 初始化、导入、回填和维护脚本
│  ├─ tests/            # 后端测试
│  ├─ data/             # 本地运行数据目录，默认不提交内容
│  ├─ .env.example      # 后端环境变量模板
│  └─ requirements.txt
├─ scripts/             # 辅助脚本
├─ start-project.ps1    # Windows 一键启动脚本
└─ package.json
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

可选配置：

- `TAVILY_API_KEY`：用于外围风向/搜索证据。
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

也可以在 Windows 下执行：

```bash
start.cmd
```

该脚本要求已经安装前端依赖，并已创建 `backend/venv`。

## 测试

前端类型检查：

```bash
npm run typecheck
```

后端测试：

```bash
cd backend
venv\Scripts\activate
cd ..
npm run test:backend
```

部分后端测试依赖历史样本数据库。开源仓库默认不包含真实数据库，因此这些测试需要先初始化或导入对应样本数据后再运行。

## 图表缓存说明

原始开发目录中的 `backend/data/charts/` 是运行时生成的历史图表缓存。它不是核心源码，默认不提交到开源仓库。

如果你本地已经有图表文件，可以放到：

```text
backend/data/charts/YYYY-MM-DD/
```

文件名格式示例：

```text
sh600000_daily.gif
sh600000_min.gif
```

然后执行：

```bash
cd backend
python scripts/backfill_chart_snapshot_index.py
```

脚本会把磁盘上的图表文件回填到数据库索引中。

## 第三方数据源和 NewsNow MCP

本项目可以配置 NewsNow 热点源：

```env
NEWSNOW_BASE_URL=https://newsnow.busiyi.world
NEWSNOW_HOME_SOURCE_ID=cls-telegraph
```

如果你需要本地 MCP 服务，建议使用官方包：

```bash
npx -y newsnow-mcp-server
```

来源和许可证见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## 开源发布说明

以下内容不应提交：

- `.env`、`backend/.env`
- API Key、Cookie、Session、浏览器 storage state
- `backend/data/*.db*`
- 日志文件
- `node_modules/`、`backend/venv/`、`dist/`
- `__pycache__/`、`*.pyc`
- 本地答辩、论文、分析报告等非项目运行文件

上传前建议再次扫描敏感信息：

```bash
Get-ChildItem -Recurse -File | Select-String -Pattern "API_KEY|TOKEN|COOKIE|SESSION|SECRET|ak_|tvly-"
```

安全问题反馈方式见 [SECURITY.md](./SECURITY.md)。

## License

MIT License. See [LICENSE](./LICENSE).
