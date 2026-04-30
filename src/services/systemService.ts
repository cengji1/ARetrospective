/*
 * 文件说明：系统配置接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiGet, apiPut } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。

export interface SystemStatus {  // 定义 SystemStatus 接口，说明对象应该具备哪些字段。
  online: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: 'realtime'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  serverTime: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  lastSyncDate: string | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  tradeCalendarLoaded: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  tradeCalendarOpenDays: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  tradeCalendarPolicy: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface NewsNowSettings {  // 定义 NewsNowSettings 接口，说明对象应该具备哪些字段。
  baseUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  homeSourceId: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceWhitelist: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface NewsNowSettingsUpdate {  // 定义 NewsNowSettingsUpdate 接口，说明对象应该具备哪些字段。
  baseUrl?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  homeSourceId: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceWhitelist: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalSignalItem {  // 定义 ExternalSignalItem 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  value: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  change: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  status: 'up' | 'down' | 'flat'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalUsSectorMove {  // 定义 ExternalUsSectorMove 接口，说明对象应该具备哪些字段。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  changePct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sampleSize: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderTicker: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderChangePct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketCap: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  volume: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  industries: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalUsIndustryMove {  // 定义 ExternalUsIndustryMove 接口，说明对象应该具备哪些字段。
  industry: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  changePct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketCap: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  volume: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceUrl: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalAshareCoreStock {  // 定义 ExternalAshareCoreStock 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  role: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  board: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeAlignmentScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timingRole: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreEligible: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeNote: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalAshareMapping {  // 定义 ExternalAshareMapping 接口，说明对象应该具备哪些字段。
  mappingId: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  direction: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  theme: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  aShareSectorHint: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  aShareSectors: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usLabels: Array<{ kind: string; label: string; changePct: number }>; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usDriver: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  summary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  watchPoints: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  risks: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strength: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  focusTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreStocks: ExternalAshareCoreStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalCloseReportSource {  // 定义 ExternalCloseReportSource 接口，说明对象应该具备哪些字段。
  title: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  url: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  source: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  publishedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface ExternalWindData {  // 定义 ExternalWindData 接口，说明对象应该具备哪些字段。
  asOf: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  tradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  finalized: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  archiveState: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  missingSections: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  finalSyncAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usCloseReport: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usCloseReportGeneratedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usCloseReportUsTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usCloseReportSources: ExternalCloseReportSource[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketBoardSource: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usIndices: ExternalSignalItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rates: ExternalSignalItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  fx: ExternalSignalItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usSectorWinners: ExternalUsSectorMove[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usSectorLosers: ExternalUsSectorMove[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usIndustryWinners: ExternalUsIndustryMove[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usIndustryLosers: ExternalUsIndustryMove[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  aShareFocusDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  positiveMappings: ExternalAshareMapping[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  negativeMappings: ExternalAshareMapping[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export const fetchSystemStatus = async (): Promise<SystemStatus> => {  // 定义 fetchSystemStatus 函数或组件，封装这部分 UI 或业务处理。
  return apiGet<SystemStatus>('/api/system/status');  // 返回当前函数的处理结果或页面要渲染的结构。
};

export const fetchExternalWind = async (date?: string): Promise<ExternalWindData> => {  // 定义 fetchExternalWind 函数或组件，封装这部分 UI 或业务处理。
  return apiGet<ExternalWindData>('/api/system/external-wind', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
};

export const fetchNewsNowSettings = async (): Promise<NewsNowSettings> => {  // 定义 fetchNewsNowSettings 函数或组件，封装这部分 UI 或业务处理。
  return apiGet<NewsNowSettings>('/api/system/newsnow-settings');  // 返回当前函数的处理结果或页面要渲染的结构。
};

export const updateNewsNowSettings = async (  // 定义 updateNewsNowSettings，保存当前模块需要的配置、数据或中间结果。
  payload: NewsNowSettingsUpdate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<NewsNowSettings> => {  // 渲染 <NewsNowSettings> 元素或组件，组成当前页面的一部分界面。
  return apiPut<NewsNowSettings>('/api/system/newsnow-settings', {  // 返回当前函数的处理结果或页面要渲染的结构。
    base_url: payload.baseUrl, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    home_source_id: payload.homeSourceId, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_whitelist: payload.sourceWhitelist, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
};
