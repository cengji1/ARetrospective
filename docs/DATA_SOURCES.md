# Data Sources

This project separates source code from runtime data. The open-source repository includes schema, scripts, mock data and integration points, but it does not include private credentials, cookies or production databases.

## Built-in Local Data

| Data | Source | Notes |
| --- | --- | --- |
| Mock market snapshot | `backend/scripts/mock_data.json` | Used for local bootstrap when no private database is available. |
| SQLite schema | `backend/app/models/tables.py` | Created by `backend/scripts/init_db.py`. |
| Chart snapshot index | `backend/scripts/backfill_chart_snapshot_index.py` | Rebuilds DB index from local chart files. |

The README screenshots were captured from a local historical sample database. That database is runtime data and is intentionally not included in the repository.

## Optional External Integrations

| Capability | Configuration | Required By |
| --- | --- | --- |
| Market and historical data | AkShare / public interfaces | Market snapshots, limit-up review, historical archives. |
| NewsNow feed | `NEWSNOW_BASE_URL`, `NEWSNOW_HOME_SOURCE_ID` | News and 7x24 feed pages. |
| Tavily search | `TAVILY_API_KEY` | Evidence collection and external wind reports. |
| LongCat LLM | `LONGCAT_API_KEY`, `LONGCAT_MODEL` | AI-assisted reports and summaries. |
| Authenticated collectors | Cookie header, storage state or signing secret | Sources that require login or signed requests. |

## Secrets and Credentials

Do not commit:

- real API keys
- cookies
- browser storage state
- session tokens
- production SQLite databases
- logs containing request or diagnostic data

Use `backend/.env.example` as a template and keep real values in local `.env` files.

## Data Disclaimer

Market data and derived analytics may be delayed, incomplete or inaccurate. The project is designed for research and review tooling. It is not a trading system and does not provide investment advice.
