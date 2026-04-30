/*
 * 文件说明：NewsNow 接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiGet } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。

export type NewsNowColumn = 'finance' | 'tech' | 'china' | 'world';  // 定义 NewsNowColumn 类型，约束这类数据的字段结构。

export interface NewsNowSource {  // 定义 NewsNowSource 接口，说明对象应该具备哪些字段。
  id: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  title?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  column: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  home?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  color?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  interval?: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface NewsNowFeedItem {  // 定义 NewsNowFeedItem 接口，说明对象应该具备哪些字段。
  id: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  title: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  url: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mobileUrl?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pubDate?: number | string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  extraInfo?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceId: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceTitle?: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface NewsNowFeed {  // 定义 NewsNowFeed 接口，说明对象应该具备哪些字段。
  source: NewsNowSource; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedTime?: number | string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: NewsNowFeedItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

type CacheEntry<T> = {  // 定义 CacheEntry 类型，约束这类数据的字段结构。
  value: T; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  expiresAt: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

export type FetchOptions = {  // 定义 FetchOptions 类型，约束这类数据的字段结构。
  force?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  preferCache?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  signal?: AbortSignal; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timeoutMs?: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

const CACHE_TTL_MS = 90_000;  // 定义 CACHE_TTL_MS，保存当前模块需要的配置、数据或中间结果。
export const DEFAULT_NEWSNOW_CARD_SOURCE_IDS = [  // 定义 DEFAULT_NEWSNOW_CARD_SOURCE_IDS，保存当前模块需要的配置、数据或中间结果。
  'cls-telegraph', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  'xueqiu-hotstock', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  'wallstreetcn-quick', // 执行当前语句，完成该位置对应的数据处理或流程控制。
] as const; // 执行当前语句，完成该位置对应的数据处理或流程控制。

export function pickDefaultCardSourceIds(  // 定义 pickDefaultCardSourceIds 函数，把这段可复用处理逻辑集中封装。
  sources: NewsNowSource[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
  cardLimit = 3,  // 定义 cardLimit，保存当前模块需要的配置、数据或中间结果。
): string[] { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const sourceIds = new Set(sources.map((item) => item.id));  // 定义 sourceIds 函数或组件，封装这部分 UI 或业务处理。
  const preferred: string[] = DEFAULT_NEWSNOW_CARD_SOURCE_IDS.filter((id) => sourceIds.has(id));  // 定义 preferred 函数或组件，封装这部分 UI 或业务处理。
  const fallback = sources.map((item) => item.id).filter((id) => !preferred.includes(id));  // 定义 fallback 函数或组件，封装这部分 UI 或业务处理。
  return [...preferred, ...fallback].slice(0, Math.max(1, cardLimit));  // 返回当前函数的处理结果或页面要渲染的结构。
}

const sourceCache = new Map<string, CacheEntry<NewsNowSource[]>>();  // 定义 sourceCache，保存当前模块需要的配置、数据或中间结果。
const sourcePending = new Map<string, Promise<NewsNowSource[]>>();  // 定义 sourcePending，保存当前模块需要的配置、数据或中间结果。
const feedCache = new Map<string, CacheEntry<NewsNowFeed>>();  // 定义 feedCache，保存当前模块需要的配置、数据或中间结果。
const feedPending = new Map<string, Promise<NewsNowFeed>>();  // 定义 feedPending，保存当前模块需要的配置、数据或中间结果。

function makeSourceKey(column?: NewsNowColumn): string {  // 定义 makeSourceKey 函数，把这段可复用处理逻辑集中封装。
  return column ? `column:${column}` : 'column:all';  // 返回当前函数的处理结果或页面要渲染的结构。
}

function makeFeedKey(sourceId: string, count: number): string {  // 定义 makeFeedKey 函数，把这段可复用处理逻辑集中封装。
  return `${sourceId}::${count}`;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function getCacheValue<T>(entry: CacheEntry<T> | undefined): T | null {  // 定义 getCacheValue 函数，把这段可复用处理逻辑集中封装。
  if (!entry) {  // 判断 (!entry) ，决定是否进入这个处理分支。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (entry.expiresAt <= Date.now()) {  // 判断 (entry.expiresAt <= Date.now()) ，决定是否进入这个处理分支。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return entry.value;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function clearNewsNowCache(): void {  // 定义 clearNewsNowCache 函数，把这段可复用处理逻辑集中封装。
  sourceCache.clear(); // 调用这行代码对应的处理能力，推进当前业务流程。
  sourcePending.clear(); // 调用这行代码对应的处理能力，推进当前业务流程。
  feedCache.clear(); // 调用这行代码对应的处理能力，推进当前业务流程。
  feedPending.clear(); // 调用这行代码对应的处理能力，推进当前业务流程。
}

export async function fetchNewsNowSources(  // 定义 fetchNewsNowSources 函数，把这段可复用处理逻辑集中封装。
  column: NewsNowColumn, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  options?: FetchOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<NewsNowSource[]> {  // 渲染 <NewsNowSource> 元素或组件，组成当前页面的一部分界面。
  const key = makeSourceKey(column);  // 定义 key，保存当前模块需要的配置、数据或中间结果。
  const inflight = sourcePending.get(key);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (!options?.force) {  // 判断 (!options?.force) ，决定是否进入这个处理分支。
    const cached = getCacheValue(sourceCache.get(key));  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
    if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
      return cached;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  }

  const task = apiGet<NewsNowSource[]>(  // 定义 task，保存当前模块需要的配置、数据或中间结果。
    '/api/newsnow/sources', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { column }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { signal: options?.signal, timeoutMs: options?.timeoutMs }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  )
    .then((rows) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      sourceCache.set(key, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: rows, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      sourcePending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      return rows;  // 返回当前函数的处理结果或页面要渲染的结构。
    })
    .catch((error) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      sourcePending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      throw error; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });

  sourcePending.set(key, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchAllNewsNowSources(options?: FetchOptions): Promise<NewsNowSource[]> {  // 定义 fetchAllNewsNowSources 函数，把这段可复用处理逻辑集中封装。
  const key = makeSourceKey();  // 定义 key，保存当前模块需要的配置、数据或中间结果。
  const inflight = sourcePending.get(key);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (!options?.force) {  // 判断 (!options?.force) ，决定是否进入这个处理分支。
    const cached = getCacheValue(sourceCache.get(key));  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
    if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
      return cached;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  }

  const task = apiGet<NewsNowSource[]>(  // 定义 task，保存当前模块需要的配置、数据或中间结果。
    '/api/newsnow/sources', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { signal: options?.signal, timeoutMs: options?.timeoutMs }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  )
    .then((rows) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      sourceCache.set(key, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: rows, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      sourcePending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      return rows;  // 返回当前函数的处理结果或页面要渲染的结构。
    })
    .catch((error) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      sourcePending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      throw error; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });

  sourcePending.set(key, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchNewsNowFeed(  // 定义 fetchNewsNowFeed 函数，把这段可复用处理逻辑集中封装。
  sourceId: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  count = 20,  // 定义 count，保存当前模块需要的配置、数据或中间结果。
  options?: FetchOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<NewsNowFeed> {  // 渲染 <NewsNowFeed> 元素或组件，组成当前页面的一部分界面。
  const safeCount = Math.max(1, count);  // 定义 safeCount，保存当前模块需要的配置、数据或中间结果。
  const key = makeFeedKey(sourceId, safeCount);  // 定义 key，保存当前模块需要的配置、数据或中间结果。
  const inflight = feedPending.get(key);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (!options?.force) {  // 判断 (!options?.force) ，决定是否进入这个处理分支。
    const cached = getCacheValue(feedCache.get(key));  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
    if (cached) {  // 判断 (cached) ，决定是否进入这个处理分支。
      return cached;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  }

  const task = apiGet<NewsNowFeed>('/api/newsnow/feed', {  // 定义 task，保存当前模块需要的配置、数据或中间结果。
    sourceId, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: safeCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    preferCache: options?.preferCache ? true : undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }, { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    signal: options?.signal, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    timeoutMs: options?.timeoutMs, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  })
    .then((feed) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      feedCache.set(key, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: feed, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      feedPending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      return feed;  // 返回当前函数的处理结果或页面要渲染的结构。
    })
    .catch((error) => { // 调用这行代码对应的处理能力，推进当前业务流程。
      feedPending.delete(key); // 调用这行代码对应的处理能力，推进当前业务流程。
      throw error; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });

  feedPending.set(key, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchNewsNowHomeFeed(  // 定义 fetchNewsNowHomeFeed 函数，把这段可复用处理逻辑集中封装。
  count = 20,  // 定义 count，保存当前模块需要的配置、数据或中间结果。
  column: NewsNowColumn = 'finance', // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<NewsNowFeed> {  // 渲染 <NewsNowFeed> 元素或组件，组成当前页面的一部分界面。
  return apiGet<NewsNowFeed>('/api/newsnow/home-feed', { count, column });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function prefetchNewsNowHome(  // 定义 prefetchNewsNowHome 函数，把这段可复用处理逻辑集中封装。
  column: NewsNowColumn = 'finance', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  count = 10,  // 定义 count，保存当前模块需要的配置、数据或中间结果。
  cardLimit = 3,  // 定义 cardLimit，保存当前模块需要的配置、数据或中间结果。
  options?: FetchOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<void> {  // 渲染 <void> 元素或组件，组成当前页面的一部分界面。
  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    const sources = await fetchNewsNowSources(column, options);  // 定义 sources，保存当前模块需要的配置、数据或中间结果。
    const sourceIds = pickDefaultCardSourceIds(sources, cardLimit);  // 定义 sourceIds，保存当前模块需要的配置、数据或中间结果。
    const tasks: Array<Promise<unknown>> = [fetchNewsNowHomeFeed(count, column)];  // 定义 tasks，保存当前模块需要的配置、数据或中间结果。
    if (sourceIds.length > 0) {  // 判断 (sourceIds.length > 0) ，决定是否进入这个处理分支。
      tasks.push( // 调用这行代码对应的处理能力，推进当前业务流程。
        ...sourceIds.map((sourceId) => fetchNewsNowFeed(sourceId, count, options)),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      );
    }
    await Promise.allSettled(tasks); // 等待异步调用完成，再继续处理返回数据。
  } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    // Prefetch failures should not block page rendering.
  }
}
