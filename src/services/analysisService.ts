/*
 * 文件说明：分析接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

/**
 * Deep analysis data service: sectors + sentiment + curated manual boards.
 */
import { shouldUseMock, apiGet } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import type { SentimentHistory } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。
import { generateSentimentHistory } from '../mocks/sentimentHistory'; // 导入 ../mocks/sentimentHistory，让本文件能调用对应的函数、类型或组件。

/** API sector detail */
export interface SectorDetail {  // 定义 SectorDetail 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalSealMoney: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sectorChange: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: Array<{ // 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    floatVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    totalVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealMoney: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    firstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    openCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    board: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }>; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalyst: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  logic: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sustainability: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  capitalFlow: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    mainForce: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    retail: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    institution: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    netInflow: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
  sourceType?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rawName?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  canonicalKey?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  canonicalLabel?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface JiuyanActionStock {  // 定义 JiuyanActionStock 接口，说明对象应该具备哪些字段。
  stockOrder: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latestPrice: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardHint: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pctChange: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  analysisTitle: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  analysis: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  articleUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  articleId: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface JiuyanActionBoard {  // 定义 JiuyanActionBoard 接口，说明对象应该具备哪些字段。
  boardOrder: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  canonicalKey?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  canonicalLabel?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topicReason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: JiuyanActionStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface JiuyanActionSnapshot {  // 定义 JiuyanActionSnapshot 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  diagramUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  fetchedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boards: JiuyanActionBoard[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface MarketTrendHistoryItem {  // 定义 MarketTrendHistoryItem 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitDownCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  northFlow: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxHeight: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  contBoardCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  promotionRate: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** Fetch sector data */
export async function fetchSectors(date: string): Promise<SectorDetail[]> {  // 定义 fetchSectors 函数，把这段可复用处理逻辑集中封装。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 150)); // 等待异步调用完成，再继续处理返回数据。
    const { computeSectorStats, SECTOR_CATALYSTS } = await import( // 等待异步调用完成，再继续处理返回数据。
      '../mocks/sectorData' // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
    const { STOCK_DB } = await import('../mocks/stockData'); // 等待异步调用完成，再继续处理返回数据。
    const stats = computeSectorStats(STOCK_DB);  // 定义 stats，保存当前模块需要的配置、数据或中间结果。
    return stats.map((s: any) => {  // 返回当前函数的处理结果或页面要渲染的结构。
      const cat = SECTOR_CATALYSTS.find((c: any) => c.sector === s.name);  // 定义 cat 函数或组件，封装这部分 UI 或业务处理。
      return {  // 返回当前函数的处理结果或页面要渲染的结构。
        name: s.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        limitUpCount: s.limitUpCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        friedCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        totalSealMoney: s.totalSealMoney, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        sectorChange: s.sectorChange, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        stocks: [], // 执行当前语句，完成该位置对应的数据处理或流程控制。
        catalyst: cat?.catalyst ?? null, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        logic: cat?.logic ?? null, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        sustainability: cat?.sustainability ?? null, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        capitalFlow: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
          mainForce: { buy: 0, sell: 0 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          retail: { buy: 0, sell: 0 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          institution: { buy: 0, sell: 0 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          netInflow: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        sourceType: 'mock', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        rawName: s.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        canonicalKey: s.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        canonicalLabel: s.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      };
    });
  }

  return apiGet<SectorDetail[]>('/api/daily/sectors', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

/** Fetch Jiuyan curated action snapshot */
export async function fetchJiuyanAction(  // 定义 fetchJiuyanAction 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<JiuyanActionSnapshot> {  // 渲染 <JiuyanActionSnapshot> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 80)); // 等待异步调用完成，再继续处理返回数据。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      requestedDate: date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      actualDate: date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      sourceUrl: '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      diagramUrl: '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      boardCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      stockCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      fetchedAt: '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      boards: [], // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  return apiGet<JiuyanActionSnapshot>('/api/daily/jiuyan-action', { date });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export type JiuyangActionStock = JiuyanActionStock;  // 定义 JiuyangActionStock 类型，约束这类数据的字段结构。
export type JiuyangActionBoard = JiuyanActionBoard;  // 定义 JiuyangActionBoard 类型，约束这类数据的字段结构。
export type JiuyangActionSnapshot = JiuyanActionSnapshot;  // 定义 JiuyangActionSnapshot 类型，约束这类数据的字段结构。
export const fetchJiuyangAction = fetchJiuyanAction;  // 定义 fetchJiuyangAction，保存当前模块需要的配置、数据或中间结果。

/** Fetch sentiment history */
export async function fetchSentimentHistory(  // 定义 fetchSentimentHistory 函数，把这段可复用处理逻辑集中封装。
  days = 10,  // 定义 days，保存当前模块需要的配置、数据或中间结果。
  endDate?: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<SentimentHistory[]> {  // 渲染 <SentimentHistory> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 100)); // 等待异步调用完成，再继续处理返回数据。
    const data = generateSentimentHistory(endDate || 'today', days);  // 定义 data，保存当前模块需要的配置、数据或中间结果。
    return data.map((d) => ({  // 返回当前函数的处理结果或页面要渲染的结构。
      date: d.date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      score: d.score, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      limitUpCount: d.limitUpCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      friedRate: d.friedRate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      premium: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    }));
  }

  const params: Record<string, string | number> = { days };  // 定义 params，保存当前模块需要的配置、数据或中间结果。
  if (endDate) {  // 判断 (endDate) ，决定是否进入这个处理分支。
    params.end_date = endDate; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }
  return apiGet<SentimentHistory[]>('/api/sentiment/history', params);  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchMarketTrendHistory(  // 定义 fetchMarketTrendHistory 函数，把这段可复用处理逻辑集中封装。
  days = 20,  // 定义 days，保存当前模块需要的配置、数据或中间结果。
  endDate?: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<MarketTrendHistoryItem[]> {  // 渲染 <MarketTrendHistoryItem> 元素或组件，组成当前页面的一部分界面。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 100)); // 等待异步调用完成，再继续处理返回数据。
    const data = generateSentimentHistory(endDate || 'today', days);  // 定义 data，保存当前模块需要的配置、数据或中间结果。
    return data.map((d, index, rows) => {  // 返回当前函数的处理结果或页面要渲染的结构。
      const score = d.score;  // 定义 score，保存当前模块需要的配置、数据或中间结果。
      const limitDownCount = Math.max(0, Math.round((65 - score) / 6));  // 定义 limitDownCount，保存当前模块需要的配置、数据或中间结果。
      const maxHeight = Math.max(1, Math.min(6, Math.round(score / 18)));  // 定义 maxHeight，保存当前模块需要的配置、数据或中间结果。
      const contBoardCount = Math.max(1, Math.round(score / 9));  // 定义 contBoardCount，保存当前模块需要的配置、数据或中间结果。
      const promotionRate = Math.max(12, Math.min(82, Math.round(score * 0.7)));  // 定义 promotionRate，保存当前模块需要的配置、数据或中间结果。
      const totalAmount = 900 + score * 8 + index * 12;  // 定义 totalAmount，保存当前模块需要的配置、数据或中间结果。
      const northFlow = Math.round((score - 50) * 8) / 10;  // 定义 northFlow，保存当前模块需要的配置、数据或中间结果。
      return {  // 返回当前函数的处理结果或页面要渲染的结构。
        date: d.date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        score, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        totalAmount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        limitUpCount: d.limitUpCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        limitDownCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        northFlow, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        maxHeight, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        contBoardCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        promotionRate: rows.length > 0 ? promotionRate : null, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      };
    });
  }

  const params: Record<string, string | number> = { days };  // 定义 params，保存当前模块需要的配置、数据或中间结果。
  if (endDate) {  // 判断 (endDate) ，决定是否进入这个处理分支。
    params.end_date = endDate; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }
  return apiGet<MarketTrendHistoryItem[]>('/api/sentiment/market-history', params);  // 返回当前函数的处理结果或页面要渲染的结构。
}
