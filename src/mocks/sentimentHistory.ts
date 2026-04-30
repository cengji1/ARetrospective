/*
 * 文件说明：sentimentHistory模拟数据。
 * 作用：用于本地开发或接口缺失时提供前端页面可展示的占位业务数据。
 */

import { generateDayScore } from '../utils/dateSeed'; // 导入 ../utils/dateSeed，让本文件能调用对应的函数、类型或组件。

export interface SentimentHistoryItem {  // 定义 SentimentHistoryItem 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 生成近 N 日情绪历史数据 */
export const generateSentimentHistory = (  // 定义 generateSentimentHistory，保存当前模块需要的配置、数据或中间结果。
  endDate: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  days = 10,  // 定义 days，保存当前模块需要的配置、数据或中间结果。
): SentimentHistoryItem[] => { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const result: SentimentHistoryItem[] = [];  // 定义 result，保存当前模块需要的配置、数据或中间结果。
  const end = endDate === 'today' ? new Date() : new Date(endDate);  // 定义 end，保存当前模块需要的配置、数据或中间结果。

  for (let i = days - 1; i >= 0; i--) {  // 遍历数据集合，逐项执行同一套处理逻辑。
    const d = new Date(end);  // 定义 d，保存当前模块需要的配置、数据或中间结果。
    d.setDate(d.getDate() - i); // 调用这行代码对应的处理能力，推进当前业务流程。
    const dateStr = d.toISOString().split('T')[0];  // 定义 dateStr，保存当前模块需要的配置、数据或中间结果。
    const score = generateDayScore(dateStr);  // 定义 score，保存当前模块需要的配置、数据或中间结果。

    // 基于分数派生其他指标
    const limitUpCount = Math.round(score * 0.85 + 5);  // 定义 limitUpCount，保存当前模块需要的配置、数据或中间结果。
    const friedRate = Math.max(5, 60 - score * 0.5);  // 定义 friedRate，保存当前模块需要的配置、数据或中间结果。

    result.push({ date: dateStr, score, limitUpCount, friedRate }); // 调用这行代码对应的处理能力，推进当前业务流程。
  }
  return result;  // 返回当前函数的处理结果或页面要渲染的结构。
};
