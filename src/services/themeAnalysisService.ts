/*
 * 文件说明：题材分析接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import { apiGet } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import type { StockThemeAnalysisSnapshot, StockThemeBoardSnapshot } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。

export async function fetchStockThemeAnalysis(  // 定义 fetchStockThemeAnalysis 函数，把这段可复用处理逻辑集中封装。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  options?: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode?: 'close' | 'external'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
): Promise<StockThemeAnalysisSnapshot> {  // 渲染 <StockThemeAnalysisSnapshot> 元素或组件，组成当前页面的一部分界面。
  return apiGet<StockThemeAnalysisSnapshot>('/api/theme-analysis/stock', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    code, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh: options?.refresh ?? false, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: options?.mode ?? 'close', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}

export async function fetchStockThemeBoard(date: string): Promise<StockThemeBoardSnapshot> {  // 定义 fetchStockThemeBoard 函数，把这段可复用处理逻辑集中封装。
  return apiGet<StockThemeBoardSnapshot>('/api/theme-analysis/board', {  // 返回当前函数的处理结果或页面要渲染的结构。
    date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });
}
