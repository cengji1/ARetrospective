/*
 * 文件说明：龙虎榜接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

/**
 * 龙虎榜数据服务
 */
import { shouldUseMock, apiGet } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import { fetchSystemStatus } from './systemService'; // 导入 ./systemService，让本文件能调用对应的函数、类型或组件。
import type { // 开始从 ../types/stock 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  DragonSectorSummary, // 导入 DragonSectorSummary，供当前文件在业务逻辑或界面渲染中直接引用。
  DragonTigerItem, // 导入 DragonTigerItem，供当前文件在业务逻辑或界面渲染中直接引用。
  StockHistory, // 导入 StockHistory，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../types/stock'; // 完成从 ../types/stock 的多成员导入。
import { // 开始从 ../mocks/dragonData 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  DRAGON_TIGER_DB, // 导入 DRAGON_TIGER_DB，供当前文件在业务逻辑或界面渲染中直接引用。
  getMockDataByDate, // 导入 getMockDataByDate，供当前文件在业务逻辑或界面渲染中直接引用。
  getMockSeatHistory, // 导入 getMockSeatHistory，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../mocks/dragonData'; // 完成从 ../mocks/dragonData 的多成员导入。

type CacheEntry<T> = {  // 定义 CacheEntry 类型，约束这类数据的字段结构。
  value: T; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  expiresAt: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

const DRAGON_CACHE_TTL_MS = 45_000;  // 定义 DRAGON_CACHE_TTL_MS，保存当前模块需要的配置、数据或中间结果。
const dragonListCache = new Map<string, CacheEntry<DragonTigerItem[]>>();  // 定义 dragonListCache，保存当前模块需要的配置、数据或中间结果。
const dragonListPending = new Map<string, Promise<DragonTigerItem[]>>();  // 定义 dragonListPending，保存当前模块需要的配置、数据或中间结果。
const dragonSectorCache = new Map<string, CacheEntry<DragonSectorSummary[]>>();  // 定义 dragonSectorCache，保存当前模块需要的配置、数据或中间结果。
const dragonSectorPending = new Map<string, Promise<DragonSectorSummary[]>>();  // 定义 dragonSectorPending，保存当前模块需要的配置、数据或中间结果。

const resolvePrimarySector = (item: DragonTigerItem): string => {  // 定义 resolvePrimarySector 函数或组件，封装这部分 UI 或业务处理。
  const primary = String(item.primarySector || '').trim();  // 定义 primary，保存当前模块需要的配置、数据或中间结果。
  if (primary) {  // 判断 (primary) ，决定是否进入这个处理分支。
    return primary;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const sectors = Array.isArray(item.sectors) ? item.sectors : [];  // 定义 sectors，保存当前模块需要的配置、数据或中间结果。
  const first = String(sectors[0] || '').trim();  // 定义 first，保存当前模块需要的配置、数据或中间结果。
  return first || '未分类';  // 返回当前函数的处理结果或页面要渲染的结构。
};

const buildSectorSummaryFromList = (items: DragonTigerItem[]): DragonSectorSummary[] => {  // 定义 buildSectorSummaryFromList 函数或组件，封装这部分 UI 或业务处理。
  const grouped = new Map<string, DragonSectorSummary>();  // 定义 grouped，保存当前模块需要的配置、数据或中间结果。
  const dedupByCode = new Map<string, DragonTigerItem>();  // 定义 dedupByCode，保存当前模块需要的配置、数据或中间结果。

  items.forEach((item) => { // 遍历集合中的每一项，逐条完成后续处理。
    const prev = dedupByCode.get(item.code);  // 定义 prev，保存当前模块需要的配置、数据或中间结果。
    if (!prev) {  // 判断 (!prev) ，决定是否进入这个处理分支。
      dedupByCode.set(item.code, item); // 调用这行代码对应的处理能力，推进当前业务流程。
      return; // 返回计算或组装后的结果，交给调用方继续使用。
    }
    const prevKey = [Math.abs(Number(prev.netAmount || 0)), Number(prev.score || 0)];  // 定义 prevKey，保存当前模块需要的配置、数据或中间结果。
    const nextKey = [Math.abs(Number(item.netAmount || 0)), Number(item.score || 0)];  // 定义 nextKey，保存当前模块需要的配置、数据或中间结果。
    if (nextKey[0] > prevKey[0] || (nextKey[0] === prevKey[0] && nextKey[1] > prevKey[1])) {  // 判断 (nextKey[0] > prevKey[0] || (nextKey[0] === prevKey[0] && nextKey[1] > prevKey[1])) ，决定是否进入这个处理分支。
      dedupByCode.set(item.code, item); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
  });

  dedupByCode.forEach((item) => { // 遍历集合中的每一项，逐条完成后续处理。
    const sector = resolvePrimarySector(item);  // 定义 sector，保存当前模块需要的配置、数据或中间结果。
    if (!grouped.has(sector)) {  // 判断 (!grouped.has(sector)) ，决定是否进入这个处理分支。
      grouped.set(sector, { // 调用这行代码对应的处理能力，推进当前业务流程。
        name: sector, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        stockCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        codes: [], // 执行当前语句，完成该位置对应的数据处理或流程控制。
        totalNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        institutionNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        youziNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        retailNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        quantNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        northNetAmount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      });
    }
    const row = grouped.get(sector)!;  // 定义 row，保存当前模块需要的配置、数据或中间结果。
    row.stockCount += 1; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.codes.push(item.code); // 调用这行代码对应的处理能力，推进当前业务流程。
    row.totalNetAmount += Number(item.netAmount || 0); // 调用这行代码对应的处理能力，推进当前业务流程。
  });

  return Array.from(grouped.values())  // 返回当前函数的处理结果或页面要渲染的结构。
    .map((row) => ({  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      ...row, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      codes: row.codes.sort(),  // 对数组排序，决定数据展示或计算的先后顺序。
      totalNetAmount: Number(row.totalNetAmount.toFixed(2)), // 调用这行代码对应的处理能力，推进当前业务流程。
    }))
    .sort((a, b) => Math.abs(b.totalNetAmount) - Math.abs(a.totalNetAmount));  // 对数组排序，决定数据展示或计算的先后顺序。
};

/** 获取龙虎榜列表 */
export async function fetchDragonList(  // 定义 fetchDragonList 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<DragonTigerItem[]> {  // 渲染 <DragonTigerItem> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 150)); // 等待异步调用完成，再继续处理返回数据。
    // dragonData mock 支持按日期获取
    const data = getMockDataByDate(date);  // 定义 data，保存当前模块需要的配置、数据或中间结果。
    return data ?? DRAGON_TIGER_DB;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const cached = dragonListCache.get(date);  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
  if (cached && cached.expiresAt > Date.now()) {  // 判断 (cached && cached.expiresAt > Date.now()) ，决定是否进入这个处理分支。
    return cached.value;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const inflight = dragonListPending.get(date);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const task = (async () => {  // 定义 task 函数或组件，封装这部分 UI 或业务处理。
    const first = await apiGet<DragonTigerItem[]>('/api/dragon/list', { date });  // 定义 first，保存当前模块需要的配置、数据或中间结果。
    if (first.length > 0) {  // 判断 (first.length > 0) ，决定是否进入这个处理分支。
      dragonListCache.set(date, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: first, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + DRAGON_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      return first;  // 返回当前函数的处理结果或页面要渲染的结构。
    }

    try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
      const status = await fetchSystemStatus();  // 定义 status，保存当前模块需要的配置、数据或中间结果。
      const fallbackDate = status.lastSyncDate;  // 定义 fallbackDate，保存当前模块需要的配置、数据或中间结果。
      if (!fallbackDate || fallbackDate === date) {  // 判断 (!fallbackDate || fallbackDate === date) ，决定是否进入这个处理分支。
        return first;  // 返回当前函数的处理结果或页面要渲染的结构。
      }
      const fallback = await apiGet<DragonTigerItem[]>('/api/dragon/list', {  // 定义 fallback，保存当前模块需要的配置、数据或中间结果。
        date: fallbackDate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      });
      const resolved = fallback.length > 0 ? fallback : first;  // 定义 resolved，保存当前模块需要的配置、数据或中间结果。
      if (resolved.length > 0) {  // 判断 (resolved.length > 0) ，决定是否进入这个处理分支。
        dragonListCache.set(date, { // 调用这行代码对应的处理能力，推进当前业务流程。
          value: resolved, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          expiresAt: Date.now() + DRAGON_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
        });
      }
      return resolved;  // 返回当前函数的处理结果或页面要渲染的结构。
    } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      return first;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  })().finally(() => { // 调用这行代码对应的处理能力，推进当前业务流程。
    dragonListPending.delete(date); // 调用这行代码对应的处理能力，推进当前业务流程。
  });

  dragonListPending.set(date, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

/** 获取龙虎榜板块汇总 */
export async function fetchDragonSectorSummary(  // 定义 fetchDragonSectorSummary 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<DragonSectorSummary[]> {  // 渲染 <DragonSectorSummary> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 120)); // 等待异步调用完成，再继续处理返回数据。
    const data = getMockDataByDate(date) ?? DRAGON_TIGER_DB;  // 定义 data，保存当前模块需要的配置、数据或中间结果。
    return buildSectorSummaryFromList(data);  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const cached = dragonSectorCache.get(date);  // 定义 cached，保存当前模块需要的配置、数据或中间结果。
  if (cached && cached.expiresAt > Date.now()) {  // 判断 (cached && cached.expiresAt > Date.now()) ，决定是否进入这个处理分支。
    return cached.value;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  const inflight = dragonSectorPending.get(date);  // 定义 inflight，保存当前模块需要的配置、数据或中间结果。
  if (inflight) {  // 判断 (inflight) ，决定是否进入这个处理分支。
    return inflight;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const task = (async () => {  // 定义 task 函数或组件，封装这部分 UI 或业务处理。
    const first = await apiGet<DragonSectorSummary[]>('/api/dragon/sector-summary', { date });  // 定义 first，保存当前模块需要的配置、数据或中间结果。
    if (first.length > 0) {  // 判断 (first.length > 0) ，决定是否进入这个处理分支。
      dragonSectorCache.set(date, { // 调用这行代码对应的处理能力，推进当前业务流程。
        value: first, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        expiresAt: Date.now() + DRAGON_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
      });
      return first;  // 返回当前函数的处理结果或页面要渲染的结构。
    }

    try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
      const status = await fetchSystemStatus();  // 定义 status，保存当前模块需要的配置、数据或中间结果。
      const fallbackDate = status.lastSyncDate;  // 定义 fallbackDate，保存当前模块需要的配置、数据或中间结果。
      if (!fallbackDate || fallbackDate === date) {  // 判断 (!fallbackDate || fallbackDate === date) ，决定是否进入这个处理分支。
        return first;  // 返回当前函数的处理结果或页面要渲染的结构。
      }
      const fallback = await apiGet<DragonSectorSummary[]>('/api/dragon/sector-summary', {  // 定义 fallback，保存当前模块需要的配置、数据或中间结果。
        date: fallbackDate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      });
      const resolved = fallback.length > 0 ? fallback : first;  // 定义 resolved，保存当前模块需要的配置、数据或中间结果。
      if (resolved.length > 0) {  // 判断 (resolved.length > 0) ，决定是否进入这个处理分支。
        dragonSectorCache.set(date, { // 调用这行代码对应的处理能力，推进当前业务流程。
          value: resolved, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          expiresAt: Date.now() + DRAGON_CACHE_TTL_MS, // 调用这行代码对应的处理能力，推进当前业务流程。
        });
      }
      return resolved;  // 返回当前函数的处理结果或页面要渲染的结构。
    } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      return first;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
  })().finally(() => { // 调用这行代码对应的处理能力，推进当前业务流程。
    dragonSectorPending.delete(date); // 调用这行代码对应的处理能力，推进当前业务流程。
  });

  dragonSectorPending.set(date, task); // 调用这行代码对应的处理能力，推进当前业务流程。
  return task;  // 返回当前函数的处理结果或页面要渲染的结构。
}

/** 获取席位历史回测 */
export async function fetchDragonSeatHistory(  // 定义 fetchDragonSeatHistory 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  seatName: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  period: 'day1' | 'day3' = 'day1', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limit = 20,  // 定义 limit，保存当前模块需要的配置、数据或中间结果。
): Promise<StockHistory> {  // 渲染 <StockHistory> 元素或组件，组成当前页面的一部分界面。
  if (!seatName.trim()) {  // 判断 (!seatName.trim()) ，决定是否进入这个处理分支。
    return { winRate: 0, avgPremium: 0, records: [] };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 120)); // 等待异步调用完成，再继续处理返回数据。
    return getMockSeatHistory(seatName);  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  return apiGet<StockHistory>('/api/dragon/seat-history', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    seatName, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    period, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}
