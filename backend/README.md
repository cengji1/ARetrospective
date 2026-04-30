# Backend

FastAPI 后端服务，负责数据同步、复盘数据查询、管理接口和本地 SQLite 存储。

## 安装

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

修改 `.env` 中的 `ADMIN_TOKEN`。如需启用外部搜索、AI 报告或登录态采集，请填写对应第三方服务配置。

## 初始化

```bash
python scripts/init_db.py
python scripts/import_mock.py
```

运行数据会写入 `backend/data/`，该目录默认不提交到 Git。

## 启动

```bash
uvicorn app.main:app --reload
```

访问 http://localhost:8000/docs 查看 OpenAPI 文档。

## 鉴权

`/api/admin/*` 等受保护接口使用 `ADMIN_TOKEN`：

- `Authorization: Bearer <ADMIN_TOKEN>`
- 或 `X-Admin-Token: <ADMIN_TOKEN>`，取决于 `ADMIN_AUTH_MODE`

不要把真实 `.env`、数据库、日志、Cookie 或 storage state 提交到公开仓库。
