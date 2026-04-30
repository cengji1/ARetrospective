/*
 * 文件说明：首页接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

/** Home data service: snapshot + headline feed */
import { shouldUseMock, apiGet } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import { fetchSystemStatus } from './systemService'; // 导入 ./systemService，让本文件能调用对应的函数、类型或组件。
import { formatLocalDate } from '../utils/date'; // 导入 ../utils/date，让本文件能调用对应的函数、类型或组件。
import { // 开始从 ./newsNowService 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  fetchNewsNowHomeFeed, // 导入 fetchNewsNowHomeFeed，供当前文件在业务逻辑或界面渲染中直接引用。
  fetchNewsNowFeed, // 导入 fetchNewsNowFeed，供当前文件在业务逻辑或界面渲染中直接引用。
  fetchNewsNowSources, // 导入 fetchNewsNowSources，供当前文件在业务逻辑或界面渲染中直接引用。
  pickDefaultCardSourceIds, // 导入 pickDefaultCardSourceIds，供当前文件在业务逻辑或界面渲染中直接引用。
  type NewsNowFeedItem, // 导入 type NewsNowFeedItem，供当前文件在业务逻辑或界面渲染中直接引用。
} from './newsNowService'; // 完成从 ./newsNowService 的多成员导入。
import type { // 开始从 ../types/stock 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  HomeMarket, // 导入 HomeMarket，供当前文件在业务逻辑或界面渲染中直接引用。
  LadderTier, // 导入 LadderTier，供当前文件在业务逻辑或界面渲染中直接引用。
  NewsItem, // 导入 NewsItem，供当前文件在业务逻辑或界面渲染中直接引用。
  Stock, // 导入 Stock，供当前文件在业务逻辑或界面渲染中直接引用。
  FriedStock, // 导入 FriedStock，供当前文件在业务逻辑或界面渲染中直接引用。
  PromotionStat, // 导入 PromotionStat，供当前文件在业务逻辑或界面渲染中直接引用。
  YesterdayLimitUpStats, // 导入 YesterdayLimitUpStats，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../types/stock'; // 完成从 ../types/stock 的多成员导入。

import { HOME_MARKET, HOME_LADDER, NEWS_FEED } from '../mocks/homeData'; // 导入 ../mocks/homeData，让本文件能调用对应的函数、类型或组件。
import { STOCK_DB } from '../mocks/stockData'; // 导入 ../mocks/stockData，让本文件能调用对应的函数、类型或组件。
import { PROMOTION_STATS, YESTERDAY_STATS } from '../mocks/marketEcoData'; // 导入 ../mocks/marketEcoData，让本文件能调用对应的函数、类型或组件。

const RED_KEYWORDS = ['利好', '突破', '大涨', '新高', '涨停', '爆发'];  // 定义 RED_KEYWORDS，保存当前模块需要的配置、数据或中间结果。
const WARN_KEYWORDS = ['利空', '风险', '暴跌', '回撤', '警告', '下调'];  // 定义 WARN_KEYWORDS，保存当前模块需要的配置、数据或中间结果。

const SNAPSHOT_CACHE_TTL_MS = 45_000;  // 定义 SNAPSHOT_CACHE_TTL_MS，保存当前模块需要的配置、数据或中间结果。
const NEWS_CACHE_TTL_MS = 45_000;  // 定义 NEWS_CACHE_TTL_MS，保存当前模块需要的配置、数据或中间结果。
const STATUS_CACHE_TTL_MS = 30_000;  // 定义 STATUS_CACHE_TTL_MS，保存当前模块需要的配置、数据或中间结果。

type CacheEntry<T> = {  // 定义 CacheEntry 类型，约束这类数据的字段结构。
  value: T; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  expiresAt: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

const snapshotCache = new Map<string, CacheEntry<SnapshotData>>();  // 定义 snapshotCache，保存当前模块需要的配置、数据或中间结果。
const snapshotPending = new Map<string, Promise<SnapshotData>>();  // 定义 snapshotPending，保存当前模块需要的配置、数据或中间结果。
const newsCache = new Map<string, CacheEntry<NewsItem[]>>();  // 定义 newsCache，保存当前模块需要的配置、数据或中间结果。
const newsPending = new Map<string, Promise<NewsItem[]>>();  // 定义 newsPending，保存当前模块需要的配置、数据或中间结果。
let statusCache: CacheEntry<{ lastSyncDate: string | null }> | null = null;  // 定义可变变量 statusCache，后续逻辑会根据情况更新它。

export interface SnapshotData {  // 定义 SnapshotData 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketDataAvailable?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  market: HomeMarket; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: Stock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedStocks: FriedStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  promotionStats: PromotionStat[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  yesterdayStats: YesterdayLimitUpStats; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  cycleResult: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    confidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  } | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dragonCodes: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

function hasAnyCurrentData(snapshot: SnapshotData): boolean {  // 定义 hasAnyCurrentData 函数，把这段可复用处理逻辑集中封装。
  return (  // 返回当前函数的处理结果或页面要渲染的结构。
    snapshot.marketDataAvailable === true || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot.stocks.length > 0 || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot.friedStocks.length > 0 || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot.promotionStats.length > 0 || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot.dragonCodes.length > 0 // 执行当前语句，完成该位置对应的数据处理或流程控制。
  );
}

function readCache<T>(entry: CacheEntry<T> | null | undefined): T | null {  // 定义 readCache 函数，把这段可复用处理逻辑集中封装。
  if (!entry) {  // 判断 (!entry) ，决定是否进入这个处理分支。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (entry.expiresAt <= Date.now()) {  // 判断 (entry.expiresAt <= Date.now()) ，决定是否进入这个处理分支。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return entry.value;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function putSnapshotCache(key: string, value: SnapshotData): void {  // 定义 putSnapshotCache 函数，把这段可复用处理逻辑集中封装。
  snapshotCache.set(key, { // 调用这行代码对应的处理能力，推进当前业务流程。
    value, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    expiresAt: Date.now() + SNAPSHOT_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
  });
}

function buildLadder(stocks: Stock[]): LadderTier[] {  // 定义 buildLadder 函数，把这段可复用处理逻辑集中封装。
  const map = new Map<number, { code: string; name: string; concept: string }[]>();  // 定义 map，保存当前模块需要的配置、数据或中间结果。
  for (const s of stocks) {  // 遍历数据集合，逐项执行同一套处理逻辑。
    if (s.board >= 2) {  // 判断 (s.board >= 2) ，决定是否进入这个处理分支。
      if (!map.has(s.board)) map.set(s.board, []);  // 判断 (!map.has(s.board)) map.set(s.board, []);，决定是否进入这个处理分支。
      map.get(s.board)!.push({ // 调用这行代码对应的处理能力，推进当前业务流程。
        code: s.code, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        name: s.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        concept: s.concepts[0] || '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      });
    }
  }
  return Array.from(map.entries())  // 返回当前函数的处理结果或页面要渲染的结构。
    .sort((a, b) => b[0] - a[0])  // 对数组排序，决定数据展示或计算的先后顺序。
    .map(([board, stocks]) => ({ board, stocks }));  // 遍历列表数据，把每个元素转换成新数据或页面节点。
}

async function fetchFallbackDate(): Promise<string | null> {  // 定义 fetchFallbackDate 函数，把这段可复用处理逻辑集中封装。
  const cached = readCache(statusCache);  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
  if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
    return cached.lastSyncDate;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    const status = await fetchSystemStatus();  // 定义 status，保存当前模块需要的配置、数据或中间结果。
    statusCache = {  // 定义 statusCache，保存当前模块需要的配置、数据或中间结果。
      value: { lastSyncDate: status.lastSyncDate || null }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      expiresAt: Date.now() + STATUS_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
    };
    return status.lastSyncDate || null;  // 返回当前函数的处理结果或页面要渲染的结构。
  } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
}

export async function fetchSnapshot(date: string): Promise<SnapshotData> {  // 定义 fetchSnapshot 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 150)); // 等待异步调用完成，再继续处理返回数据。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      requestedDate: date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      actualDate: date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      market: HOME_MARKET, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      stocks: STOCK_DB as Stock[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
      friedStocks: [] as FriedStock[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
      promotionStats: PROMOTION_STATS, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      yesterdayStats: YESTERDAY_STATS, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      cycleResult: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase: 'climax', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        label: '高潮期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        description: '市场赚钱效应强', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        suggestion: '控制仓位，注意风险', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        color: '#ef4444', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        confidence: 75, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      },
      dragonCodes: [], // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  const cached = readCache(snapshotCache.get(date));  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
  if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
    return cached;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const inflight = snapshotPending.get(date);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const task = (async () => {  // 定义 task 函数或组件，封装这部分 UI 或业务处理。
    const first = await apiGet<SnapshotData>('/api/daily/snapshot', { date });  // 定义 first，保存当前模块需要的配置、数据或中间结果。
    let resolved = first;  // 定义可变变量 resolved，后续逻辑会根据情况更新它。

    const isToday = date === formatLocalDate();  // 定义 isToday，保存当前模块需要的配置、数据或中间结果。
    const needsFallback = isToday && !hasAnyCurrentData(first);  // 定义 needsFallback，保存当前模块需要的配置、数据或中间结果。

    if (needsFallback) {  // 判断 (needsFallback) ，决定是否进入这个处理分支。
      const fallbackDate = await fetchFallbackDate();  // 定义 fallbackDate，保存当前模块需要的配置、数据或中间结果。
      if (  // 判断 (，决定是否进入这个处理分支。
        fallbackDate && // 执行当前语句，完成该位置对应的数据处理或流程控制。
        fallbackDate !== date && // 执行当前语句，完成该位置对应的数据处理或流程控制。
        fallbackDate !== first.actualDate // 执行当前语句，完成该位置对应的数据处理或流程控制。
      ) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
          const fallback = await apiGet<SnapshotData>('/api/daily/snapshot', {  // 定义 fallback，保存当前模块需要的配置、数据或中间结果。
            date: fallbackDate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          });
          if (hasAnyCurrentData(fallback)) {  // 判断 (hasAnyCurrentData(fallback)) ，决定是否进入这个处理分支。
            resolved = fallback;  // 定义 resolved，保存当前模块需要的配置、数据或中间结果。
          }
        } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
          // keep first snapshot
        }
      }
    }

    putSnapshotCache(date, resolved); // 调用这行代码对应的处理能力，推进当前业务流程。
    if (resolved.actualDate && resolved.actualDate !== date) {  // 判断 (resolved.actualDate && resolved.actualDate !== date) ，决定是否进入这个处理分支。
      putSnapshotCache(resolved.actualDate, resolved); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return resolved;  // 返回当前函数的处理结果或页面要渲染的结构。
  })() // 执行当前语句，完成该位置对应的数据处理或流程控制。
    .finally(() => { // 调用这行代码对应的处理能力，推进当前业务流程。
      snapshotPending.delete(date); // 调用这行代码对应的处理能力，推进当前业务流程。
    });

  snapshotPending.set(date, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function buildLadderFromStocks(stocks: Stock[]): LadderTier[] {  // 定义 buildLadderFromStocks 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) return HOME_LADDER;  // 判断 (shouldUseMock()) return HOME_LADDER;，决定是否进入这个处理分支。
  return buildLadder(stocks);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function classifyNewsType(title: string): NewsItem['type'] {  // 定义 classifyNewsType 函数，把这段可复用处理逻辑集中封装。
  if (RED_KEYWORDS.some((kw) => title.includes(kw))) {  // 判断 (RED_KEYWORDS.some((kw) => title.includes(kw))) ，决定是否进入这个处理分支。
    return 'red';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (WARN_KEYWORDS.some((kw) => title.includes(kw))) {  // 判断 (WARN_KEYWORDS.some((kw) => title.includes(kw))) ，决定是否进入这个处理分支。
    return 'warn';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return 'normal';  // 返回当前函数的处理结果或页面要渲染的结构。
}

function normalizeNewsTime(value: number | string | null | undefined): string {  // 定义 normalizeNewsTime 函数，把这段可复用处理逻辑集中封装。
  if (value === null || value === undefined || value === '') {  // 判断 (value === null || value === undefined || value === '') ，决定是否进入这个处理分支。
    return '--:--';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const n = Number(value);  // 定义 n，保存当前模块需要的配置、数据或中间结果。
  let date: Date;  // 定义可变变量 date，后续逻辑会根据情况更新它。
  if (!Number.isNaN(n) && n > 0) {  // 判断 (!Number.isNaN(n) && n > 0) ，决定是否进入这个处理分支。
    date = new Date(n);  // 定义 date，保存当前模块需要的配置、数据或中间结果。
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    date = new Date(String(value));  // 定义 date，保存当前模块需要的配置、数据或中间结果。
  }
  if (Number.isNaN(date.getTime())) {  // 判断 (Number.isNaN(date.getTime())) ，决定是否进入这个处理分支。
    return '--:--';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function mapNewsNowItemsToHome(items: NewsNowFeedItem[]): NewsItem[] {  // 定义 mapNewsNowItemsToHome 函数，把这段可复用处理逻辑集中封装。
  return items.map((item) => ({  // 返回当前函数的处理结果或页面要渲染的结构。
    time: normalizeNewsTime(item.pubDate), // 调用这行代码对应的处理能力，推进当前业务流程。
    title: `[${item.sourceName}] ${item.title}`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: classifyNewsType(item.title), // 调用这行代码对应的处理能力，推进当前业务流程。
  }));
}

function hasResolvedNewsTime(items: NewsItem[]): boolean {  // 定义 hasResolvedNewsTime 函数，把这段可复用处理逻辑集中封装。
  return items.some((item) => item.time !== '--:--');  // 返回当前函数的处理结果或页面要渲染的结构。
}

async function fetchHomeNews(limit: number): Promise<NewsItem[]> {  // 定义 fetchHomeNews 函数，把这段可复用处理逻辑集中封装。
  let primaryRows: NewsItem[] = [];  // 定义可变变量 primaryRows，后续逻辑会根据情况更新它。

  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    const feed = await fetchNewsNowHomeFeed(limit, 'finance');  // 定义 feed，保存当前模块需要的配置、数据或中间结果。
    primaryRows = mapNewsNowItemsToHome(feed.items);  // 定义 primaryRows，保存当前模块需要的配置、数据或中间结果。
    if (primaryRows.length === 0 || hasResolvedNewsTime(primaryRows)) {  // 判断 (primaryRows.length === 0 || hasResolvedNewsTime(primaryRows)) ，决定是否进入这个处理分支。
      return primaryRows;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  } catch (error) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    console.warn('首页快讯加载失败', error); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    const sources = await fetchNewsNowSources('finance');  // 定义 sources，保存当前模块需要的配置、数据或中间结果。
    const fallbackSourceIds = pickDefaultCardSourceIds(sources, 3);  // 定义 fallbackSourceIds，保存当前模块需要的配置、数据或中间结果。

    for (const sourceId of fallbackSourceIds) {  // 遍历数据集合，逐项执行同一套处理逻辑。
      const feed = await fetchNewsNowFeed(sourceId, limit, { preferCache: true });  // 定义 feed，保存当前模块需要的配置、数据或中间结果。
      const rows = mapNewsNowItemsToHome(feed.items);  // 定义 rows，保存当前模块需要的配置、数据或中间结果。
      if (rows.length > 0 && hasResolvedNewsTime(rows)) {  // 判断 (rows.length > 0 && hasResolvedNewsTime(rows)) ，决定是否进入这个处理分支。
        return rows;  // 返回当前函数的处理结果或页面要渲染的结构。
      }
    }
  } catch (error) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    console.warn('首页快讯时间回退失败', error); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  return primaryRows;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchNews(  // 定义 fetchNews 函数，把这段可复用处理逻辑集中封装。
  date?: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limit = 20,  // 定义 limit，保存当前模块需要的配置、数据或中间结果。
): Promise<NewsItem[]> {  // 渲染 <NewsItem> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 100)); // 等待异步调用完成，再继续处理返回数据。
    return NEWS_FEED;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  if (date && date !== formatLocalDate()) {  // 判断 (date && date !== formatLocalDate()) ，决定是否进入这个处理分支。
    return [];  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const key = `${date || 'today'}::${limit}`;  // 定义 key，保存当前模块需要的配置、数据或中间结果。
  const cached = readCache(newsCache.get(key));  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
  if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
    return cached;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const inflight = newsPending.get(key);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const task = fetchHomeNews(limit)  // 定义 task，保存当前模块需要的配置、数据或中间结果。
    .then((rows) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      newsCache.set(key, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: rows, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + NEWS_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      return rows;  // 返回当前函数的处理结果或页面要渲染的结构。
    })
    .finally(() => { // 调用这行代码对应的处理能力，推进当前业务流程。
      newsPending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
    });

  newsPending.set(key, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}
