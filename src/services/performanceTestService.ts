/*
 * 文件说明：性能测试接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiPost } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。

export interface PerformanceEndpointOption {  // 定义 PerformanceEndpointOption 接口，说明对象应该具备哪些字段。
  key: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  path: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  useInLatency: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  useInConcurrency: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface PerformanceBenchmarkItem {  // 定义 PerformanceBenchmarkItem 接口，说明对象应该具备哪些字段。
  key: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  path: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  params: Record<string, string | number | boolean>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  concurrency: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  averageMs: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  minMs: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxMs: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  success: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failed: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  successRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rating: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  errorSamples: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface PerformanceSectionResult {  // 定义 PerformanceSectionResult 接口，说明对象应该具备哪些字段。
  sectionType: 'latency' | 'concurrency'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  repeatCount: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concurrency: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  endpointCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  overallAverageMs: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalSuccess: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalFailed: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalRequests: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: PerformanceBenchmarkItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface PerformanceSuiteResult {  // 定义 PerformanceSuiteResult 接口，说明对象应该具备哪些字段。
  executedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  baseUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: 'latency' | 'concurrency' | 'full'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  targetDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  input: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    repeatCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrency: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentimentDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    marketHistoryDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    newsLimit: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    latencyEndpoints: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrencyEndpoints: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
  latency: PerformanceSectionResult | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concurrency: PerformanceSectionResult | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface PerformanceRunInput {  // 定义 PerformanceRunInput 接口，说明对象应该具备哪些字段。
  mode: 'latency' | 'concurrency' | 'full'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  targetDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  repeatCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concurrency: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sentimentDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketHistoryDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  newsLimit: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latencyEndpoints: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concurrencyEndpoints: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export const PERFORMANCE_ENDPOINT_OPTIONS: PerformanceEndpointOption[] = [  // 定义 PERFORMANCE_ENDPOINT_OPTIONS，保存当前模块需要的配置、数据或中间结果。
  {
    key: 'health', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '系统健康检查', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/health', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'system_status', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '系统状态查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/system/status', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'daily_snapshot', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '日线快照查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/daily/snapshot', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'sentiment_history', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '情绪历史查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/sentiment/history', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'daily_sectors', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '板块数据查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/daily/sectors', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'dragon_list', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '龙虎榜列表', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/dragon/list', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'auction_snapshot', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '竞价快照查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/auction/snapshot', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'market_news', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '市场新闻查询', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/market/news', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'theme_board', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '题材分析-板块', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/theme-analysis/board', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  {
    key: 'market_trend_history', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: '市场趋势历史', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: '/api/sentiment/market-history', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInLatency: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    useInConcurrency: false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
];

export const DEFAULT_LATENCY_ENDPOINT_KEYS = PERFORMANCE_ENDPOINT_OPTIONS.filter(  // 定义 DEFAULT_LATENCY_ENDPOINT_KEYS，保存当前模块需要的配置、数据或中间结果。
  (item) => item.useInLatency, // 执行当前语句，完成该位置对应的数据处理或流程控制。
).map((item) => item.key);  // 遍历列表数据，把每个元素转换成新数据或页面节点。

export const DEFAULT_CONCURRENCY_ENDPOINT_KEYS = PERFORMANCE_ENDPOINT_OPTIONS.filter(  // 定义 DEFAULT_CONCURRENCY_ENDPOINT_KEYS，保存当前模块需要的配置、数据或中间结果。
  (item) => item.useInConcurrency, // 执行当前语句，完成该位置对应的数据处理或流程控制。
).map((item) => item.key);  // 遍历列表数据，把每个元素转换成新数据或页面节点。

export async function runPerformanceTest(  // 定义 runPerformanceTest 函数，把这段可复用处理逻辑集中封装。
  payload: PerformanceRunInput, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  options?: { signal?: AbortSignal }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<PerformanceSuiteResult> {  // 渲染 <PerformanceSuiteResult> 元素或组件，组成当前页面的一部分界面。
  return apiPost<PerformanceSuiteResult>(  // 返回当前函数的处理结果或页面要渲染的结构。
    '/api/system/performance-test/run', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    options, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  );
}
