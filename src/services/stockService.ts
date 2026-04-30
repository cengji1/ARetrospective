/*
 * 文件说明：股票数据接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

import type { Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。
import { shouldUseMock } from './apiClient'; // 导入 ./apiClient，让本文件能调用对应的函数、类型或组件。
import { STOCK_DB } from '../mocks/stockData'; // 导入 ../mocks/stockData，让本文件能调用对应的函数、类型或组件。
import { fetchSnapshot } from './homeService'; // 导入 ./homeService，让本文件能调用对应的函数、类型或组件。
import { formatLocalDate } from '../utils/date'; // 导入 ../utils/date，让本文件能调用对应的函数、类型或组件。

/**
 * 获取涨停个股列表（ReviewPage 使用）
 */
export const fetchStockList = async (date?: string): Promise<Stock[]> => {  // 定义 fetchStockList 函数或组件，封装这部分 UI 或业务处理。
  if (shouldUseMock()) {  // 判断 (shouldUseMock()) ，决定是否进入这个处理分支。
    await new Promise((r) => setTimeout(r, 200)); // 等待异步调用完成，再继续处理返回数据。
    return [...STOCK_DB];  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  // API 模式：从 snapshot 获取 stocks
  const snapshot = await fetchSnapshot(date || formatLocalDate());  // 定义 snapshot，保存当前模块需要的配置、数据或中间结果。
  return snapshot.stocks;  // 返回当前函数的处理结果或页面要渲染的结构。
};
