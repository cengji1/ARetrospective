# Architecture

短线社采用前后端分离架构。前端负责复盘工作台、图表交互和用户工作流；后端负责统一 API、数据同步、缓存管理和本地持久化。

## Component View

```mermaid
flowchart TB
  subgraph Frontend["Frontend"]
    React["React Pages"]
    Components["Reusable Components"]
    Services["API Client Services"]
  end

  subgraph Backend["Backend"]
    FastAPI["FastAPI Routers"]
    Domain["Domain Services"]
    Collectors["Collectors"]
    Scripts["Maintenance Scripts"]
  end

  subgraph Storage["Local Storage"]
    SQLite[("SQLite")]
    Charts["Chart Snapshots"]
    Logs["Runtime Logs"]
  end

  subgraph External["Optional External Sources"]
    Market["Market Data"]
    News["NewsNow / News Feeds"]
    Search["Tavily Search"]
    LLM["LongCat LLM"]
  end

  React --> Components --> Services --> FastAPI
  FastAPI --> Domain --> SQLite
  Domain --> Charts
  Scripts --> Collectors --> External
  Collectors --> SQLite
  Domain --> Search
  Domain --> LLM
```

## Request Flow

```mermaid
sequenceDiagram
  participant UI as React UI
  participant Client as API Client
  participant API as FastAPI Router
  participant Service as Domain Service
  participant DB as SQLite

  UI->>Client: Load target date and view
  Client->>API: GET /api/...
  API->>Service: Validate parameters and query domain data
  Service->>DB: Read snapshot / cache / user data
  DB-->>Service: Rows
  Service-->>API: Response model
  API-->>Client: JSON
  Client-->>UI: Render charts and tables
```

## Runtime Data Boundary

The repository intentionally excludes local runtime data:

- `.env` and `backend/.env`
- SQLite databases under `backend/data/`
- logs
- browser storage state and cookies
- generated chart caches

Use `backend/.env.example` and initialization scripts to recreate a local runtime environment.
