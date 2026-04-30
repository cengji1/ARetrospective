/*
 * 文件说明：用户数据接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiDelete, apiGet, apiPost, apiPut, shouldUseMock } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import type { TradeRecord, WatchPlan } from '../types/my'; // 导入 ../types/my，让本文件能调用对应的函数、类型或组件。

export interface DiaryItem {  // 定义 DiaryItem 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  content: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface DeleteResult {  // 定义 DeleteResult 接口，说明对象应该具备哪些字段。
  deleted: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AddedResult {  // 定义 AddedResult 接口，说明对象应该具备哪些字段。
  added: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface UpdatedResult {  // 定义 UpdatedResult 接口，说明对象应该具备哪些字段。
  updated: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

const TRADES_KEY = 'trades_v1';  // 定义 TRADES_KEY，保存当前模块需要的配置、数据或中间结果。
const DIARY_KEY = 'diary_v1';  // 定义 DIARY_KEY，保存当前模块需要的配置、数据或中间结果。
const WATCHPLAN_KEY = 'watchplan_v1';  // 定义 WATCHPLAN_KEY，保存当前模块需要的配置、数据或中间结果。
const WATCHLIST_KEY = 'watchlist_v1';  // 定义 WATCHLIST_KEY，保存当前模块需要的配置、数据或中间结果。
const CHECKLIST_KEY = 'checklist_v1';  // 定义 CHECKLIST_KEY，保存当前模块需要的配置、数据或中间结果。

function readJson<T>(key: string, fallback: T): T {  // 定义 readJson 函数，把这段可复用处理逻辑集中封装。
  if (typeof window === 'undefined') {  // 判断 (typeof window === 'undefined') ，决定是否进入这个处理分支。
    return fallback;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    const raw = localStorage.getItem(key);  // 定义 raw，保存当前模块需要的配置、数据或中间结果。
    return raw ? (JSON.parse(raw) as T) : fallback;  // 返回当前函数的处理结果或页面要渲染的结构。
  } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return fallback;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
}

function writeJson<T>(key: string, value: T): void {  // 定义 writeJson 函数，把这段可复用处理逻辑集中封装。
  if (typeof window === 'undefined') {  // 判断 (typeof window === 'undefined') ，决定是否进入这个处理分支。
    return; // 返回计算或组装后的结果，交给调用方继续使用。
  }
  localStorage.setItem(key, JSON.stringify(value)); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function buildId(): string {  // 定义 buildId 函数，把这段可复用处理逻辑集中封装。
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {  // 判断 (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') ，决定是否进入这个处理分支。
    return crypto.randomUUID();  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function readTrades(): TradeRecord[] {  // 定义 readTrades 函数，把这段可复用处理逻辑集中封装。
  return readJson<TradeRecord[]>(TRADES_KEY, []);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function writeTrades(rows: TradeRecord[]): void {  // 定义 writeTrades 函数，把这段可复用处理逻辑集中封装。
  writeJson(TRADES_KEY, rows); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function readDiaryMap(): Record<string, string> {  // 定义 readDiaryMap 函数，把这段可复用处理逻辑集中封装。
  return readJson<Record<string, string>>(DIARY_KEY, {});  // 返回当前函数的处理结果或页面要渲染的结构。
}

function writeDiaryMap(rows: Record<string, string>): void {  // 定义 writeDiaryMap 函数，把这段可复用处理逻辑集中封装。
  writeJson(DIARY_KEY, rows); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function readWatchPlans(): WatchPlan[] {  // 定义 readWatchPlans 函数，把这段可复用处理逻辑集中封装。
  return readJson<WatchPlan[]>(WATCHPLAN_KEY, []);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function writeWatchPlans(rows: WatchPlan[]): void {  // 定义 writeWatchPlans 函数，把这段可复用处理逻辑集中封装。
  writeJson(WATCHPLAN_KEY, rows); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function readWatchlist(): string[] {  // 定义 readWatchlist 函数，把这段可复用处理逻辑集中封装。
  return readJson<string[]>(WATCHLIST_KEY, []);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function writeWatchlist(rows: string[]): void {  // 定义 writeWatchlist 函数，把这段可复用处理逻辑集中封装。
  writeJson(WATCHLIST_KEY, rows); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function readChecklistMap(): Record<string, string[]> {  // 定义 readChecklistMap 函数，把这段可复用处理逻辑集中封装。
  return readJson<Record<string, string[]>>(CHECKLIST_KEY, {});  // 返回当前函数的处理结果或页面要渲染的结构。
}

function writeChecklistMap(rows: Record<string, string[]>): void {  // 定义 writeChecklistMap 函数，把这段可复用处理逻辑集中封装。
  writeJson(CHECKLIST_KEY, rows); // 调用这行代码对应的处理能力，推进当前业务流程。
}

export async function fetchTrades(date: string): Promise<TradeRecord[]> {  // 定义 fetchTrades 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    return readTrades().filter((item) => item.date === date);  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiGet<TradeRecord[]>('/api/user/trades', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function createTrade(  // 定义 createTrade 函数，把这段可复用处理逻辑集中封装。
  trade: Omit<TradeRecord, 'id' | 'createdAt'>,  // 渲染 <TradeRecord> 元素或组件，组成当前页面的一部分界面。
): Promise<TradeRecord> {  // 渲染 <TradeRecord> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const created: TradeRecord = {  // 定义 created，保存当前模块需要的配置、数据或中间结果。
      ...trade, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      id: buildId(), // 调用这行代码对应的处理能力，推进当前业务流程。
      createdAt: Date.now(), // 调用这行代码对应的处理能力，推进当前业务流程。
    };
    writeTrades([created, ...readTrades()]); // 调用这行代码对应的处理能力，推进当前业务流程。
    return created;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiPost<TradeRecord>('/api/user/trades', trade);  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function removeTradeById(id: string): Promise<DeleteResult> {  // 定义 removeTradeById 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    writeTrades(readTrades().filter((item) => item.id !== id));  // 按条件筛选数组，只留下符合页面或业务需要的数据。
    return { deleted: true };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiDelete<DeleteResult>(`/api/user/trades/${encodeURIComponent(id)}`);  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchDiary(date: string): Promise<DiaryItem> {  // 定义 fetchDiary 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const diaryMap = readDiaryMap();  // 定义 diaryMap，保存当前模块需要的配置、数据或中间结果。
    return { date, content: diaryMap[date] || '' };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiGet<DiaryItem>('/api/user/diary', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function saveDiary(date: string, content: string): Promise<DiaryItem> {  // 定义 saveDiary 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const diaryMap = readDiaryMap();  // 定义 diaryMap，保存当前模块需要的配置、数据或中间结果。
    diaryMap[date] = content; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    writeDiaryMap(diaryMap); // 调用这行代码对应的处理能力，推进当前业务流程。
    return { date, content };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiPut<DiaryItem>('/api/user/diary', { date, content });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchWatchPlans(date: string): Promise<WatchPlan[]> {  // 定义 fetchWatchPlans 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    return readWatchPlans().filter((item) => item.date === date);  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiGet<WatchPlan[]>('/api/user/watchplan', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function createWatchPlan(  // 定义 createWatchPlan 函数，把这段可复用处理逻辑集中封装。
  plan: Omit<WatchPlan, 'id' | 'createdAt'>,  // 渲染 <WatchPlan> 元素或组件，组成当前页面的一部分界面。
): Promise<WatchPlan> {  // 渲染 <WatchPlan> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const created: WatchPlan = {  // 定义 created，保存当前模块需要的配置、数据或中间结果。
      ...plan, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      id: buildId(), // 调用这行代码对应的处理能力，推进当前业务流程。
      createdAt: Date.now(), // 调用这行代码对应的处理能力，推进当前业务流程。
    };
    writeWatchPlans([created, ...readWatchPlans()]); // 调用这行代码对应的处理能力，推进当前业务流程。
    return created;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiPost<WatchPlan>('/api/user/watchplan', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date: plan.date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: plan.code, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: plan.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    current_board: plan.currentBoard, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: plan.reason, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    strategy: plan.strategy, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function removeWatchPlanById(id: string): Promise<DeleteResult> {  // 定义 removeWatchPlanById 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    writeWatchPlans(readWatchPlans().filter((item) => item.id !== id));  // 按条件筛选数组，只留下符合页面或业务需要的数据。
    return { deleted: true };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiDelete<DeleteResult>(`/api/user/watchplan/${encodeURIComponent(id)}`);  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchWatchlistCodes(): Promise<string[]> {  // 定义 fetchWatchlistCodes 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    return readWatchlist();  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiGet<string[]>('/api/user/watchlist');  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function addWatchlistCode(code: string): Promise<AddedResult> {  // 定义 addWatchlistCode 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const current = readWatchlist();  // 定义 current，保存当前模块需要的配置、数据或中间结果。
    if (!current.includes(code)) {  // 判断 (!current.includes(code)) ，决定是否进入这个处理分支。
      writeWatchlist([...current, code]); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return { added: true };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiPost<AddedResult>('/api/user/watchlist', { code });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function removeWatchlistCode(code: string): Promise<DeleteResult> {  // 定义 removeWatchlistCode 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    writeWatchlist(readWatchlist().filter((item) => item !== code));  // 按条件筛选数组，只留下符合页面或业务需要的数据。
    return { deleted: true };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiDelete<DeleteResult>(`/api/user/watchlist/${encodeURIComponent(code)}`);  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchChecklist(date: string): Promise<string[]> {  // 定义 fetchChecklist 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const rows = readChecklistMap();  // 定义 rows，保存当前模块需要的配置、数据或中间结果。
    return rows[date] || [];  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiGet<string[]>('/api/user/checklist', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function saveChecklist(  // 定义 saveChecklist 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  checkedItems: string[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<UpdatedResult> {  // 渲染 <UpdatedResult> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    const rows = readChecklistMap();  // 定义 rows，保存当前模块需要的配置、数据或中间结果。
    rows[date] = checkedItems; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    writeChecklistMap(rows); // 调用这行代码对应的处理能力，推进当前业务流程。
    return { updated: true };  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return apiPut<UpdatedResult>('/api/user/checklist', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_items: checkedItems, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}
