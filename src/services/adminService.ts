/*
 * 文件说明：管理后台接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiGet, apiPost } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。

export interface AdminSyncPolicy {  // 定义 AdminSyncPolicy 接口，说明对象应该具备哪些字段。
  requiredSteps: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  chartSnapshotEnabled: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dabankeEnrichEnabled: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradaySyncEnabled: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminConceptEnrichment {  // 定义 AdminConceptEnrichment 接口，说明对象应该具备哪些字段。
  statisticDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  total: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  enriched: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  fallback: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coverage: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  fallbackReason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminRuntimeSchedule {  // 定义 AdminRuntimeSchedule 接口，说明对象应该具备哪些字段。
  backgroundJobsEnabled: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  startupBackfillRunning: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dailyPlanTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dailyRetryIntervalMinutes: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dailyLastRunAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dailyNextRunAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradayIntervalSeconds: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradayWindows: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradayWindowActive: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradayLastRunAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradayNextRunAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminSyncRuntime {  // 定义 AdminSyncRuntime 接口，说明对象应该具备哪些字段。
  running: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  source: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  message: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  currentDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  currentDateIndex: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalDates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  completedDates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pendingDates: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  currentStep: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  currentStepIndex: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  completedSteps: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalSteps: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  startedAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedAt: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  lastError: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminStatus {  // 定义 AdminStatus 接口，说明对象应该具备哪些字段。
  lastSyncDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  lastSyncTime: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  intradaySyncTime: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  steps: Record<string, string>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  syncPolicy: AdminSyncPolicy; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  runtimeSchedule: AdminRuntimeSchedule; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  syncRuntime: AdminSyncRuntime; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dbSizeBytes: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  recordCounts: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  tradeCalendar: Record<string, unknown>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  conceptEnrichment: AdminConceptEnrichment; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  syncBacklog: AdminSyncBacklog; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminSyncLogItem {  // 定义 AdminSyncLogItem 接口，说明对象应该具备哪些字段。
  id: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timestamp: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  successCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  complete: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failedSteps: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  results: Record<string, string>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
}

export interface AdminSyncLogsResponse {  // 定义 AdminSyncLogsResponse 接口，说明对象应该具备哪些字段。
  limit: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: AdminSyncLogItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminSyncBacklog {  // 定义 AdminSyncBacklog 接口，说明对象应该具备哪些字段。
  trackedStartDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  targetEndDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  trackedTradeDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  syncedTradeDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingTradeDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingDates: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminBatchSyncItem {  // 定义 AdminBatchSyncItem 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  complete: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failedSteps: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  results: Record<string, string>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
}

export interface AdminBatchSyncResponse {  // 定义 AdminBatchSyncResponse 接口，说明对象应该具备哪些字段。
  started: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  running: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  message: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  fromDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  toDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  targetDates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  completedDates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failedDates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  remainingMissingDates: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  remainingMissingCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  syncRuntime: AdminSyncRuntime | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: AdminBatchSyncItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminExternalWindStatus {  // 定义 AdminExternalWindStatus 接口，说明对象应该具备哪些字段。
  targetTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latestExpectedTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  snapshotPresent: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  staleSnapshot: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  finalized: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  complete: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  archiveState: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingSections: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingSectionCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  asOf: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  finalSyncAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  analysisTrigger: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dataIntegrityComplete: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  integrityIssues: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reportPresent: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mappingPresent: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystSupplementComplete: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystFocusDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystExpectedCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystCachedCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystReadyCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminTavilyUsageItem {  // 定义 AdminTavilyUsageItem 接口，说明对象应该具备哪些字段。
  keyIndex: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  keyLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  checkedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ok: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  statusCode: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  error: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usage: Record<string, string | number | boolean | null>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
}

export interface AdminTavilyUsageResponse {  // 定义 AdminTavilyUsageResponse 接口，说明对象应该具备哪些字段。
  configuredKeys: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  checkedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: AdminTavilyUsageItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminTavilyDiagnosticProbe {  // 定义 AdminTavilyDiagnosticProbe 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ok: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  statusCode: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  error: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  details: Record<string, string | number | boolean | null>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
}

export interface AdminTavilyDiagnosticItem {  // 定义 AdminTavilyDiagnosticItem 接口，说明对象应该具备哪些字段。
  keyIndex: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  keyLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  checkedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usageProbe: AdminTavilyDiagnosticProbe; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  searchProbe: AdminTavilyDiagnosticProbe; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminTavilyDiagnosticResponse {  // 定义 AdminTavilyDiagnosticResponse 接口，说明对象应该具备哪些字段。
  configuredKeys: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  checkedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: AdminTavilyDiagnosticItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AdminCacheStatusItem {  // 定义 AdminCacheStatusItem 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  table: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  count: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latest: Record<string, string | number | boolean>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
}

export interface AdminCacheStatusResponse {  // 定义 AdminCacheStatusResponse 接口，说明对象应该具备哪些字段。
  generatedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  items: AdminCacheStatusItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface TriggerAdminSyncInput {  // 定义 TriggerAdminSyncInput 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingOnly?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export async function fetchAdminStatus(): Promise<AdminStatus> {  // 定义 fetchAdminStatus 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminStatus>('/api/admin/status');  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchAdminSyncLogs(limit = 12): Promise<AdminSyncLogsResponse> {  // 定义 fetchAdminSyncLogs 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminSyncLogsResponse>('/api/admin/sync-logs', { limit });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchAdminCacheStatus(): Promise<AdminCacheStatusResponse> {  // 定义 fetchAdminCacheStatus 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminCacheStatusResponse>('/api/admin/cache-status');  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function triggerAdminSync(  // 定义 triggerAdminSync 函数，把这段可复用处理逻辑集中封装。
  input: TriggerAdminSyncInput, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<Record<string, string>> {  // 渲染 <Record> 元素或组件，组成当前页面的一部分界面。
  return apiPost<Record<string, string>>('/api/admin/sync', undefined, {  // 返回当前函数的处理结果或页面要渲染的结构。
    date: input.date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    missingOnly: input.missingOnly ?? true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function triggerAdminBatchSync(input?: {  // 定义 triggerAdminBatchSync 函数，把这段可复用处理逻辑集中封装。
  missingOnly?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxDates?: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}): Promise<AdminBatchSyncResponse> {  // 渲染 <AdminBatchSyncResponse> 元素或组件，组成当前页面的一部分界面。
  return apiPost<AdminBatchSyncResponse>('/api/admin/sync-batch', undefined, {  // 返回当前函数的处理结果或页面要渲染的结构。
    missingOnly: input?.missingOnly ?? true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    maxDates: input?.maxDates ?? 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function fetchAdminExternalWindStatus(date?: string): Promise<AdminExternalWindStatus> {  // 定义 fetchAdminExternalWindStatus 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminExternalWindStatus>('/api/admin/external-wind/status', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function triggerAdminExternalWindSync(date?: string): Promise<AdminExternalWindStatus> {  // 定义 triggerAdminExternalWindSync 函数，把这段可复用处理逻辑集中封装。
  return apiPost<AdminExternalWindStatus>('/api/admin/external-wind/sync', undefined, {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function triggerAdminExternalWindAnalysis(  // 定义 triggerAdminExternalWindAnalysis 函数，把这段可复用处理逻辑集中封装。
  date?: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<AdminExternalWindStatus> {  // 渲染 <AdminExternalWindStatus> 元素或组件，组成当前页面的一部分界面。
  return apiPost<AdminExternalWindStatus>('/api/admin/external-wind/analyze', undefined, {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function fetchAdminTavilyUsage(): Promise<AdminTavilyUsageResponse> {  // 定义 fetchAdminTavilyUsage 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminTavilyUsageResponse>('/api/admin/external-wind/tavily-usage');  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function fetchAdminTavilyDiagnostics(): Promise<AdminTavilyDiagnosticResponse> {  // 定义 fetchAdminTavilyDiagnostics 函数，把这段可复用处理逻辑集中封装。
  return apiGet<AdminTavilyDiagnosticResponse>('/api/admin/external-wind/tavily-diagnostics');  // 返回当前函数的处理结果或页面要渲染的结构。
}
